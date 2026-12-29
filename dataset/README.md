# mistyrain520/testcase-design-bench

Initial Harbor dataset containing two requirement-driven test case design tasks:

| Task | Domain |
| --- | --- |
| `mistyrain520/tcd-game-001` | Timed online chest: 5/10/30/60 minutes, daily reset |
| `mistyrain520/tcd-ecommerce-001` | E-commerce checkout |

Run `harbor dataset sync .` after changing task contents or `dataset.toml`.
The timed-chest task uses semantic test-point evaluation with a hidden rubric.
The e-commerce task still uses the initial structural scaffold, and oracle
solutions are not implemented yet.
