# API and contract testing

Drive the real handler or the documented interface at the boundary appropriate to the scenario. Assert status, relevant headers, and required fields and types. Distinguish absent, null, and defaulted optional values where the contract does. For invalid requests assert the promised error status and payload, and check side effects where specified.

Use test identities or synthetic credentials to check documented access behavior. Exercise producer and consumer expectations against versioned schemas or existing contract fixtures. For serialization, assert meaningful values and canonical forms, including compatible older inputs when promised. Prefer parsed or normalized comparisons unless exact bytes are contractual. Avoid testing unspecified response fields or expanding into security auditing.
