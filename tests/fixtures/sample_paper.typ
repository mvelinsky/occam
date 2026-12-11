#import "template.typ": whitepaper

#show: whitepaper.with(title: [Measuring Coding Agents])

// Comment line that must be ignored
/* Nested /* block comment */ also ignored */

= Introduction <sec-intro>

As we will show later, this approach could potentially reduce latency by $O(n log n)$ in @fig-calls.

== Where they disagree

Each new model produces fewer of them, and the ones that remain are harder to spot by eye.

#figure(
  image("plot.svg"),
  caption: [The tool calls of an agent, as its harness reports them],
)

```rust
fn ignored_code_block() {
    // where they disagree by eye
}
```
