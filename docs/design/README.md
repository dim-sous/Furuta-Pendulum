# Design pages

One page per design, written by Claude and agreed to by the developer before any code of it: what was wrong, what was wanted, the designs
that were compared, the one chosen and why. A page is named by a number and a short name, as in
`01-the-map.md`. It is the record of that choice: `docs/project/decisions.md` keeps the decisions that have no page.

A page has five parts, in this order:

1. **Context.** What hurts today, and what a change costs.
2. **Goals and non-goals.** What the change must achieve, and what it leaves alone on purpose.
3. **The designs compared.** Two, each with a diagram of its parts. They differ in their parts, in what a part knows, or
   in what passes between the parts, and not only in names.
4. **The choice.** Which one, why, and what it gives up.
5. **The specification.** The inputs, the outputs, the constraints, and the checks that prove the result, in words.
   Code is written from this part.
