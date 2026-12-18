# Unreleased: a default order by due date, and an order the CEO can set for the pending list

The chief of staff now shows the pending list (the items of "Waiting on the CEO", and the open tasks of `company/todo.md` where it shows them together) in a written default order: overdue items first, then urgent (`high`) items, then the closest due date, then the oldest. Before, the order was urgency and then the age of the item (`since`). The CEO can also set an order: the chief of staff records it in a new optional file, `company/pending-order.md` (`schemas/pending-order.md`), a list of codes, highest first; the items it names come first and every other item follows in the default order.

Why: an item's age says little about what to do next, while its deadline does; and the CEO sometimes needs a different order than any rule gives.

No schema version changes: `state/1`, `todo/1` and the handoff format stay. New schema `pending-order/1`. No existing file needs `company/pending-order.md`; nothing creates it until the CEO asks to move an item.

## Order in operating-model.md

`operating-model.md`, section "The pending list and codes": right before the paragraph that starts with `Tasks you own yourself (reply to someone, follow up on a review) can go on an optional todo list,`, insert this paragraph, followed by a blank line:

`The list is shown overdue items first, then by urgency, then by the closest due date. To change that, tell the CoS ("put the vendor contract first", "move the beta launch down"): it records your order in `company/pending-order.md` and shows the list in that order. "Back to the usual order" clears it.`

Plain summary for the CEO: "Your list now puts what is due soonest first, after anything overdue and urgent; you can also ask me to move any item up or down."

## Check after applying

- `operating-model.md` mentions `company/pending-order.md` in "The pending list and codes"
