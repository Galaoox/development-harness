# Design and readability

Read when adding a mechanism, changing a responsibility boundary or porting a procedure.

Start with a thin path from the existing entry to the observable result. Identify the one source responsible for each decision and remove redundant mechanisms before optimizing. Compare the design with an unchanged path and a simpler alternative on the same concrete success and failure. State why each new abstraction exists and which real caller needs it. Keep names aligned with what the consumer observes, and keep defaults, units, validation and errors where their owners can enforce them. Remove obsolete callers and compatibility paths when the approved cutover permits it.

For a procedure port, recover the actual input/output shape, decision order, original authoritative rules, transaction and resource ownership, unresolved values and error behavior. Compare the old and new entries with the same data, including boundaries and partial failure; distinguish required compatibility from an approved improvement. Verify zero/one/many, retry effects and failure visibility where they are material. Preserve machine literals and expose any deliberate differences to reviewers. Do not claim a general improvement from a smaller diff or smoother happy path.
