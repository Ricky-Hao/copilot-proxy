# Model catalog test isolation

The startup failure test in `tests/get-models.test.ts` writes failure history to the shared default account. Its teardown now restores the model catalog lifecycle with the catalog snapshot, so `tests/model-refresh.test.ts` can assert the lifecycle of a fresh catalog. The application retains failure history across successful refreshes.

Run the two suites in CI's observed order from the generated checkout. Use explicit `./` paths to keep Bun from discovering the files in filesystem order.

```bash
bun test ./tests/get-models.test.ts ./tests/model-refresh.test.ts
```
