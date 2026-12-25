# Workflow State Machine

Maquina de estados finita generica para modelar o ciclo de vida de
entidades de negocio (pedidos, tickets, aprovacoes), com transicoes
guardadas por condicoes, callbacks de entrada/saida de estado e historico
completo de transicoes.

## Funcionalidades

- `StateMachineDefinition.add_transition(de, evento, para, guard)`:
  declara uma transicao valida, opcionalmente condicionada a uma funcao
  guarda que recebe o contexto da transicao.
- `on_enter(estado, callback)` / `on_exit(estado, callback)`: registra
  efeitos colaterais a executar ao entrar ou sair de um estado (ex:
  enviar um e-mail ao entrar em "enviado").
- `WorkflowInstance.fire(evento, contexto)`: executa uma transicao,
  levantando `InvalidTransitionError` se nao houver transicao declarada
  para o estado atual, ou `GuardRejectedError` se a guarda rejeitar o
  contexto.
- `can_fire(evento, contexto)`: verifica se uma transicao seria aceita,
  sem executa-la.
- `available_events()`: lista os eventos validos a partir do estado
  atual.
- `history`: lista completa de transicoes realizadas (de -> evento ->
  para), util para auditoria.

## Problema resolvido / Arquitetura

Entidades de negocio com ciclo de vida complexo (um pedido que passa por
criado, pago, enviado, entregue, ou pode ser cancelado em varios pontos)
sao dificeis de modelar corretamente com apenas um campo de status e
`if`s espalhados pelo codigo — e facil permitir uma transicao invalida
por engano (ex: marcar como "entregue" um pedido que nunca foi pago). Uma
maquina de estados formaliza exatamente quais transicoes sao permitidas
a partir de cada estado, rejeitando qualquer coisa fora disso. Guardas
adicionam condicoes de negocio (ex: so pode pagar se o valor for maior
que zero) sem misturar essa logica com a validacao estrutural do grafo
de estados. Callbacks de entrada/saida isolam efeitos colaterais (como
notificacoes) da logica de transicao em si.

- `src/state_machine/machine.py` — `StateMachineDefinition` (o "grafo" de
  estados e transicoes, reutilizavel entre instancias) e
  `WorkflowInstance` (o estado atual e historico de uma execucao
  especifica).

## Instalacao

```powershell
pip install -r requirements.txt
```

## Uso

```python
from state_machine.machine import StateMachineDefinition, WorkflowInstance

definition = StateMachineDefinition(initial_state="criado")
definition.add_transition("criado", "pagar", "pago", guard=lambda ctx: ctx.get("valor", 0) > 0)
definition.add_transition("pago", "enviar", "enviado")
definition.on_enter("enviado", lambda ctx: print("notificar cliente"))

pedido = WorkflowInstance(definition)
pedido.fire("pagar", context={"valor": 150})
pedido.fire("enviar")
print(pedido.history)
```

## Testes

```powershell
pytest -v
```

11 testes cobrindo transicoes validas/invalidas, guardas aceitando e
rejeitando, callbacks de entrada/saida, historico de transicoes,
verificacao sem efeitos colaterais (`can_fire`) e listagem de eventos
disponiveis, inclusive em um estado terminal.

## Limitacoes conhecidas

- Nao persiste o estado da instancia entre reinicios do processo; um
  workflow de longa duracao em producao precisaria salvar
  `current_state` e `history` em um banco de dados.
- Nao suporta estados paralelos/compostos (apenas uma maquina de estados
  simples, um estado ativo por vez).

## Licenca

MIT
