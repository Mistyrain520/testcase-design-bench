# mistyrain520/testcase-design-bench

Initial Harbor dataset containing two requirement-driven test case design tasks:

| Task | Domain |
| --- | --- |
| `mistyrain520/tcd-game-001` | Timed online chest: 5/10/30/60 minutes, daily reset |
| `mistyrain520/tcd-ecommerce-001` | Mobile shopping cart: grouping, selection, quantities, inventory, invalid items, management, and empty states |

Run `harbor dataset sync .` after changing task contents or `dataset.toml`.
Both tasks use semantic test-point evaluation with hidden rubrics. Oracle
solutions are not implemented yet.
