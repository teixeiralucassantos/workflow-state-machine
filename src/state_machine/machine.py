from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Tuple


class InvalidTransitionError(Exception):
    pass


class GuardRejectedError(Exception):
    pass


@dataclass
class TransitionRecord:
    from_state: str
    event: str
    to_state: str


@dataclass
class _Transition:
    to_state: str
    guard: Optional[Callable[[dict], bool]] = None


class StateMachineDefinition:
    """Define os estados e transicoes validas de uma maquina de estados
    finita, usada para modelar o ciclo de vida de uma entidade de negocio
    (ex: um pedido: 'criado' -> 'pago' -> 'enviado' -> 'entregue', com
    'cancelado' acessivel de varios estados). Uma transicao so e permitida
    se ela foi explicitamente declarada para o estado atual e evento, e se
    sua guarda (condicao opcional) aceitar o contexto fornecido.
    """

    def __init__(self, initial_state: str):
        self.initial_state = initial_state
        self._transitions: Dict[Tuple[str, str], _Transition] = {}
        self._on_enter: Dict[str, List[Callable[[dict], None]]] = {}
        self._on_exit: Dict[str, List[Callable[[dict], None]]] = {}

    def add_transition(
        self, from_state: str, event: str, to_state: str, guard: Callable[[dict], bool] = None
    ) -> None:
        self._transitions[(from_state, event)] = _Transition(to_state=to_state, guard=guard)

    def on_enter(self, state: str, callback: Callable[[dict], None]) -> None:
        self._on_enter.setdefault(state, []).append(callback)

    def on_exit(self, state: str, callback: Callable[[dict], None]) -> None:
        self._on_exit.setdefault(state, []).append(callback)

    def get_transition(self, from_state: str, event: str) -> Optional[_Transition]:
        return self._transitions.get((from_state, event))

    def enter_callbacks(self, state: str) -> List[Callable[[dict], None]]:
        return self._on_enter.get(state, [])

    def exit_callbacks(self, state: str) -> List[Callable[[dict], None]]:
        return self._on_exit.get(state, [])

    def available_events(self, from_state: str) -> List[str]:
        return sorted(event for (state, event) in self._transitions if state == from_state)


class WorkflowInstance:
    """Uma instancia em execucao de uma `StateMachineDefinition`, mantendo
    o estado atual e o historico completo de transicoes realizadas."""

    def __init__(self, definition: StateMachineDefinition):
        self._definition = definition
        self.current_state = definition.initial_state
        self.history: List[TransitionRecord] = []

    def can_fire(self, event: str, context: dict = None) -> bool:
        transition = self._definition.get_transition(self.current_state, event)
        if transition is None:
            return False
        if transition.guard is not None and not transition.guard(context or {}):
            return False
        return True

    def fire(self, event: str, context: dict = None) -> str:
        context = context or {}
        transition = self._definition.get_transition(self.current_state, event)
        if transition is None:
            raise InvalidTransitionError(
                f"nao ha transicao para o evento '{event}' a partir do estado '{self.current_state}'"
            )
        if transition.guard is not None and not transition.guard(context):
            raise GuardRejectedError(f"guarda rejeitou a transicao '{event}' a partir de '{self.current_state}'")

        previous_state = self.current_state
        for callback in self._definition.exit_callbacks(previous_state):
            callback(context)

        self.current_state = transition.to_state

        for callback in self._definition.enter_callbacks(self.current_state):
            callback(context)

        self.history.append(TransitionRecord(from_state=previous_state, event=event, to_state=self.current_state))
        return self.current_state

    def available_events(self) -> List[str]:
        return self._definition.available_events(self.current_state)
