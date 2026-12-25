import pytest

from state_machine.machine import StateMachineDefinition, WorkflowInstance, InvalidTransitionError, GuardRejectedError


def build_order_workflow():
    definition = StateMachineDefinition(initial_state="criado")
    definition.add_transition("criado", "pagar", "pago")
    definition.add_transition("pago", "enviar", "enviado")
    definition.add_transition("enviado", "entregar", "entregue")
    definition.add_transition("criado", "cancelar", "cancelado")
    definition.add_transition("pago", "cancelar", "cancelado")
    return definition


def test_initial_state_is_set_correctly():
    workflow = WorkflowInstance(build_order_workflow())
    assert workflow.current_state == "criado"


def test_valid_transition_changes_state():
    workflow = WorkflowInstance(build_order_workflow())
    workflow.fire("pagar")
    assert workflow.current_state == "pago"


def test_invalid_transition_raises():
    workflow = WorkflowInstance(build_order_workflow())
    with pytest.raises(InvalidTransitionError):
        workflow.fire("enviar")  # nao pode enviar sem pagar primeiro


def test_history_records_all_transitions():
    workflow = WorkflowInstance(build_order_workflow())
    workflow.fire("pagar")
    workflow.fire("enviar")
    workflow.fire("entregar")

    assert [h.event for h in workflow.history] == ["pagar", "enviar", "entregar"]
    assert workflow.history[0].from_state == "criado"
    assert workflow.history[-1].to_state == "entregue"


def test_cancel_available_from_multiple_states():
    workflow1 = WorkflowInstance(build_order_workflow())
    workflow1.fire("cancelar")
    assert workflow1.current_state == "cancelado"

    workflow2 = WorkflowInstance(build_order_workflow())
    workflow2.fire("pagar")
    workflow2.fire("cancelar")
    assert workflow2.current_state == "cancelado"


def test_guard_blocks_transition_when_condition_fails():
    definition = StateMachineDefinition(initial_state="criado")
    definition.add_transition("criado", "pagar", "pago", guard=lambda ctx: ctx.get("valor", 0) > 0)

    workflow = WorkflowInstance(definition)
    with pytest.raises(GuardRejectedError):
        workflow.fire("pagar", context={"valor": 0})


def test_guard_allows_transition_when_condition_passes():
    definition = StateMachineDefinition(initial_state="criado")
    definition.add_transition("criado", "pagar", "pago", guard=lambda ctx: ctx.get("valor", 0) > 0)

    workflow = WorkflowInstance(definition)
    workflow.fire("pagar", context={"valor": 100})
    assert workflow.current_state == "pago"


def test_can_fire_checks_without_executing_transition():
    workflow = WorkflowInstance(build_order_workflow())
    assert workflow.can_fire("pagar") is True
    assert workflow.can_fire("enviar") is False
    assert workflow.current_state == "criado"  # nao mudou


def test_on_enter_and_on_exit_callbacks_are_invoked():
    events = []
    definition = build_order_workflow()
    definition.on_exit("criado", lambda ctx: events.append("saiu-de-criado"))
    definition.on_enter("pago", lambda ctx: events.append("entrou-em-pago"))

    workflow = WorkflowInstance(definition)
    workflow.fire("pagar")

    assert events == ["saiu-de-criado", "entrou-em-pago"]


def test_available_events_lists_valid_events_for_current_state():
    workflow = WorkflowInstance(build_order_workflow())
    assert workflow.available_events() == ["cancelar", "pagar"]

    workflow.fire("pagar")
    assert workflow.available_events() == ["cancelar", "enviar"]


def test_terminal_state_has_no_available_events():
    workflow = WorkflowInstance(build_order_workflow())
    workflow.fire("pagar")
    workflow.fire("enviar")
    workflow.fire("entregar")
    assert workflow.available_events() == []
