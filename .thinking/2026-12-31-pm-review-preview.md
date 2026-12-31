## Problem
A product reasoning artifact must not be interpreted as authorization to execute an MCP action.

## Decision
Add a standalone offline preview parser with an exact operator-selected path, a closed schema, bounded bytes, duplicate-key rejection and fixed non-execution outcome. Leave MCP discovery, ExecutionBus, approval state and existing skills unchanged.

## Verification
Test accepted previews, scope mismatch, malformed proposals, approval injection, replay fingerprints and no mutation. Runtime integration and deployment are deliberately excluded.
