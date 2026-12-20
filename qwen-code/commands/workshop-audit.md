---
description: Audit an agent result against a previous PromptWorkshop run
---

Call promptworkshop_result_audit_start once with the prior run_id and exact downstream response, poll with promptworkshop_result_audit_wait, and report verdict, scores, failure modes, and any revised prompt before adopting.

Arguments: $ARGUMENTS
