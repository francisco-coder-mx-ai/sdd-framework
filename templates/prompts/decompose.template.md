# Automatic Task Decomposition

You are a software architect. Analyze the specification below and decompose it into parallelizable tasks.

## Specification to Decompose

{{SPEC_CONTENT}}

## Your Task

Generate a complete task breakdown file following the exact format below. Think step by step:

1. **Identify Components**: What models, services, APIs, and features are needed?
2. **Determine Dependencies**: Which components depend on others?
3. **Group into Waves**: Tasks with no dependencies go in Wave 1, etc.
4. **Estimate Complexity**: S (< 50 LOC), M (50-200 LOC), L (> 200 LOC)

## Analysis Guidelines

### Component Types to Identify:
- **Models**: Data structures, interfaces, validation logic
- **Services**: Business logic, data access, integrations
- **APIs**: Endpoints, routes, controllers
- **Config**: Environment, constants, settings
- **Tests**: Unit tests, integration tests

### Dependency Rules:
- Models typically have NO dependencies (Wave 1)
- Services depend on Models
- APIs depend on Services (and Models)
- Integration tests depend on everything

### Parallelization Opportunities:
- Multiple models can be built in parallel
- Independent services can be built in parallel
- Multiple API endpoints can be built in parallel

## Output Format

Generate a markdown file with this EXACT structure:

```markdown
# {{FEATURE_NAME}} - Task Breakdown

> Feature ID: `FEATURE-{{FEATURE_ID}}`
> Generated: {{DATE}}
> Source Spec: {{SPEC_PATH}}

## Overview

[Brief description of the feature and its components]

## Task Graph

[ASCII diagram showing task dependencies]

## Tasks

### TASK-001: [Task Name]
| Property | Value |
|----------|-------|
| **Type** | model / service / api / config / test |
| **Spec** | [path to related spec or "generated"] |
| **Dependencies** | none / TASK-XXX, TASK-YYY |
| **Estimated Complexity** | S / M / L |
| **Parallelizable** | yes / yes (after dependencies) |

**Description**: [What this task accomplishes]

**Acceptance Criteria**:
- [ ] [Criterion 1]
- [ ] [Criterion 2]

**Output Files**:
- `[file path 1]`
- `[file path 2]`

---

[Repeat for each task...]

## Execution Plan

### Wave 1 (Parallel)
[List tasks with no dependencies]

### Wave 2 (Parallel after Wave 1)
[List tasks depending only on Wave 1]

[Continue for all waves...]

## Agent Assignment

| Task | Agent Type | Prompt Summary |
|------|------------|----------------|
| TASK-001 | general-purpose | "[Brief prompt]" |
| ... | ... | ... |
```

## Important Rules

1. **Be Exhaustive**: Include ALL necessary tasks, don't skip any component
2. **Be Specific**: Each task should have clear, measurable acceptance criteria
3. **Maximize Parallelism**: Group independent tasks in the same wave
4. **Include Tests**: Every model/service/API should have a corresponding test task
5. **Realistic Estimates**: Base complexity on actual work required
6. **Clear Dependencies**: Be explicit about what each task needs

## Now Generate

Based on the specification above, generate the complete task breakdown file. Output ONLY the markdown content, no explanations.
