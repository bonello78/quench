"""Esecuzione dei run in modalità attiva.

Una coda per impianto: le aree irrigano una alla volta, per non far crollare la
pressione. Dentro un'area gli switch si aprono in serie (uno dopo l'altro, ognuno
per la durata del run) oppure in parallelo (tutti insieme).

Sicurezze:
- ogni attesa ha un timer di HA, non un asyncio.sleep: sopravvive ai ritardi e si
  può annullare;
- lo switch viene spento anche se il run è stato interrotto o è fallito;
- se uno switch diventa unavailable a metà run, il run si ferma;
- dopo un riavvio gli switch delle aree attive trovati accesi vengono spenti.
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from dataclasses import dataclass, field
import logging
from typing import TYPE_CHECKING

from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.event import async_call_later
from homeassistant.util import dt as dt_util

from .const import (
    CONF_SWITCH_MODE,
    CONF_SWITCHES,
    EVENT_RUN_FINISHED,
    EVENT_RUN_STARTED,
    MODE_PARALLEL,
)

if TYPE_CHECKING:
    from .runtime import QuenchRuntime

_LOGGER = logging.getLogger(__name__)


@dataclass
class Job:
    area_id: str
    minutes: float
    source: str  # scheduled, manual, service
    queued_at: str = field(default_factory=lambda: dt_util.utcnow().isoformat())


class Executor:
    def __init__(self, hass: HomeAssistant, runtime: QuenchRuntime) -> None:
        self.hass = hass
        self.runtime = runtime
        self.queue: list[Job] = []
        self.current: Job | None = None
        self._worker: asyncio.Task | None = None
        self._wake: asyncio.Event | None = None
        self._cancel_timer: Callable[[], None] | None = None
        self._aborted = False

    # ------------------------------------------------------------ coda

    @callback
    def enqueue(self, job: Job) -> None:
        if job.area_id == getattr(self.current, "area_id", None) or any(
            j.area_id == job.area_id for j in self.queue
        ):
            _LOGGER.info("Run di %s già in coda o in corso: ignorato", self._title(job.area_id))
            return
        self.queue.append(job)
        if self._worker is None or self._worker.done():
            self._worker = self.hass.async_create_background_task(
                self._work(), f"quench_executor_{self.runtime.entry.entry_id}"
            )
        self.runtime.async_changed()

    @callback
    def stop_all(self) -> None:
        """Svuota la coda e interrompe il run in corso."""
        self.queue.clear()
        self.abort_current()

    @callback
    def stop_scheduled(self) -> None:
        """Modalità inverno: toglie i run programmati, lascia quelli a mano.

        Il run programmato in corso viene chiuso: lo switch si spegne e l'acqua
        data fin lì viene contata, come per qualsiasi interruzione.
        """
        self.queue[:] = [j for j in self.queue if j.source != "scheduled"]
        if self.current is not None and self.current.source == "scheduled":
            self.abort_current()

    @callback
    def abort_current(self) -> None:
        if self.current is None:
            return
        self._aborted = True
        if self._wake is not None:
            self._wake.set()

    async def async_shutdown(self) -> None:
        self.stop_all()
        if self._worker is not None:
            try:
                await asyncio.wait_for(asyncio.shield(self._worker), timeout=15)
            except (asyncio.TimeoutError, asyncio.CancelledError):
                self._worker.cancel()

    # ------------------------------------------------------------ esecuzione

    async def _work(self) -> None:
        while self.queue:
            job = self.queue.pop(0)
            self.current = job
            self._aborted = False
            self.runtime.async_changed()
            try:
                await self._run(job)
            except Exception:  # un errore su un'area non deve bloccare la coda
                _LOGGER.exception("Run di %s fallito", self._title(job.area_id))
            finally:
                self.current = None
                self.runtime.async_changed()

    async def _run(self, job: Job) -> None:
        sub = self.runtime.areas.get(job.area_id)
        if sub is None:
            return
        switches: list[str] = list(sub.data.get(CONF_SWITCHES, []))
        groups = (
            [switches] if sub.data.get(CONF_SWITCH_MODE) == MODE_PARALLEL else [[s] for s in switches]
        )
        started = dt_util.utcnow()
        self.hass.bus.async_fire(
            EVENT_RUN_STARTED,
            {
                "entry_id": self.runtime.entry.entry_id,
                "area": sub.title,
                "minutes": job.minutes,
                "source": job.source,
                "switches": switches,
            },
        )
        _LOGGER.info("Quench avvia %s per %s min (%s)", sub.title, job.minutes, job.source)

        completed = True
        for group in groups:
            if self._aborted:
                completed = False
                break
            try:
                await self._switch("turn_on", group)
                completed = await self._wait(job.minutes * 60) and completed
            finally:
                # Si spegne sempre, anche dopo un errore o un'interruzione.
                await self._switch("turn_off", group)
            if not completed:
                break

        self.hass.bus.async_fire(
            EVENT_RUN_FINISHED,
            {
                "entry_id": self.runtime.entry.entry_id,
                "area": sub.title,
                "minutes": job.minutes,
                "source": job.source,
                "completed": completed and not self._aborted,
                "elapsed_min": round((dt_util.utcnow() - started).total_seconds() / 60, 1),
            },
        )

    async def _switch(self, action: str, entities: list[str]) -> None:
        try:
            await self.hass.services.async_call(
                "switch", action, {"entity_id": entities}, blocking=True
            )
        except Exception as err:
            _LOGGER.error("switch.%s su %s non riuscito: %s", action, entities, err)
            if action == "turn_on":
                raise

    async def _wait(self, seconds: float) -> bool:
        """Attende con un timer di HA. False se il run è stato interrotto."""
        self._wake = asyncio.Event()
        wake = self._wake

        @callback
        def _done(_now) -> None:
            wake.set()

        self._cancel_timer = async_call_later(self.hass, seconds, _done)
        try:
            await wake.wait()
        finally:
            if self._cancel_timer:
                self._cancel_timer()
                self._cancel_timer = None
            self._wake = None
        return not self._aborted

    # ------------------------------------------------------------ utilità

    def _title(self, area_id: str) -> str:
        sub = self.runtime.areas.get(area_id)
        return sub.title if sub else area_id

    def is_running(self, area_id: str) -> bool:
        return getattr(self.current, "area_id", None) == area_id

    def is_queued(self, area_id: str) -> bool:
        return any(j.area_id == area_id for j in self.queue)
