# Label tables for the bcv-commons adapter

Not a collection: one JSON file per book of the Hebrew Bible, read by
[`adapters/js/bcv.mjs`](../../adapters/js/bcv.mjs) while it converts a
bcv-commons dataset where it is read. The datasets name people by neutral
codes and give no English; these tables add what the converted collections
of this repository add, by the same rules:

| Member | Content |
|---|---|
| `entities` | entity code → `acai` (ACAI identifier, where the words both sources link agree on one ACAI entity), `name` (ACAI's English name), `gloss` (the entity's most frequent name or noun in the MACULA glosses, in this book first) |
| `characters` | the speaker layer's character id → entity code, where the Entity mentions dataset joins it to one entity |
| `quotations` | quotation id → `speaker` (the English glosses of the words that name the speaker), `hearer` and `hearerBasis` (the same for the hearer, from the Addressees dataset) |

Made by [`tools/build_bcv_labels.py`](../../tools/build_bcv_labels.py) from
pinned revisions of the datasets and ACAI (named in each file's `sources`).
Licence CC BY-SA 4.0, with the attribution in each file.
