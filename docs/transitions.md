# Модель состояний статьи

| Код | Название | Описание |
|---|---|---|
| draft | Черновик | Статья создана и ожидает отправки автором. |
| on_review | На рассмотрении | Редактор принимает решение по статье. |
| revision | На доработке | Автору предоставлено три дня для повторной отправки. |
| checking | На согласовании | Корректор и юрист независимо фиксируют результаты. |
| ready | Готова к публикации | Обе проверки завершились положительно. |
| published | Опубликована | Редактор опубликовал статью. |
| rejected | Отклонена | Редактор отказал либо одна из проверок дала отрицательный результат. |
| expired | Закрыта по сроку | Система зарегистрировала истечение срока доработки. |

Начальное состояние — `draft`; конечные — `published`, `rejected`, `expired`.

## Таблица переходов

Обозначения: P = `proofreading_result`, L = `legal_result`, R = результат текущей проверки (`approved` или `rejected`). Значение ∅ соответствует NULL. Условия проверяются до регистрации результата, поля P и L заполняются только один раз. Условные строки одного действия взаимоисключающие.

| Текущее состояние | Действие | Роль | Условие | Новое состояние |
|---|---|---|---|---|
| draft | submit | author | — | on_review |
| on_review | request_revision | editor | — | revision |
| on_review | reject | editor | — | rejected |
| on_review | send_check | editor | — | checking |
| revision | submit | author | — | on_review |
| revision | expire | system | Событие таймера (3 дня) | expired |
| checking | proofread | proofreader | P=∅, L=∅ | checking |
| checking | proofread | proofreader | P=∅, L=approved, R=approved | ready |
| checking | proofread | proofreader | P=∅, L≠∅, (L=rejected или R=rejected) | rejected |
| checking | legal_check | lawyer | L=∅, P=∅ | checking |
| checking | legal_check | lawyer | L=∅, P=approved, R=approved | ready |
| checking | legal_check | lawyer | L=∅, P≠∅, (P=rejected или R=rejected) | rejected |
| ready | publish | editor | — | published |

Создание — отдельная операция `create` с начальным состоянием `draft`. `submit` допускает правку title и text. `proofread` и `legal_check` требуют соответствующего результата. Повторный результат запрещён. После обеих проверок статус вычисляется автоматически в транзакции второй проверки. `expire` вызывается ролью system вручную, фактическое время не проверяется. Из конечных состояний переходов нет.
