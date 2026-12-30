# Part 1: SQL Verifier Loop

```
mermaid
flowchart TD
    A[User Task: Natural Language Query] --> B[Generator: LLM]
    B -->|Generates SQL| C[Verifier: SQLite :memory:]
    C -->|Valid SQL & Execution OK| D[Return Final SQL & Result]
    C -->|Syntax / Schema Error| E{Attempts < 3?}
    E -->|Yes| F[Feedback: Error Message]
    F --> B
    E -->|No| G[Fail: Max Retries Reached]
```
