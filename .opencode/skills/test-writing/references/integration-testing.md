# Integration testing

Run the relevant components together through their documented boundary. Keep the interaction under test real. Use a test database with the relevant schema, an in-process service or local test endpoint, or a temporary file tree as appropriate. Stub external dependencies outside the interaction when needed for isolation or reproducibility.

Create per-test state or use proven transaction isolation and clean up on success and failure. Verify configuration points to disposable resources and avoid production databases, service URLs, and credentials. Assert observed records, side effects, or pipeline outputs through a meaningful read path. For planned interaction failures, inject the failure at the boundary and check the returned error and any required rollback or cleanup.
