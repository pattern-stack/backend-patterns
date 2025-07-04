---
tags: [meta, obsidian]
---

# Obsidian Workspace Setup

## Recommended Plugins

### Essential
1. **Dataview** - Query and display data from your notes
2. **Excalidraw** - Draw architecture diagrams
3. **Mermaid** - Already built-in for diagrams
4. **Outline** - Navigate long documents

### Nice to Have
1. **Folder Note** - Makes folders clickable
2. **Tag Wrangler** - Manage tags easily
3. **Better Word Count** - Track document stats
4. **Breadcrumbs** - Visualize note hierarchies

## Workspace Layout

### Recommended Split View
```
┌─────────────┬─────────────┐
│             │             │
│  Navigator  │   Editor    │
│  (File      │             │
│  Explorer)  │             │
│             │             │
├─────────────┼─────────────┤
│  Outline    │  Preview    │
│             │             │
└─────────────┴─────────────┘
```

## Custom CSS Snippets

Create `.obsidian/snippets/semantic-layers.css`:

```css
/* Better callouts for architecture docs */
.callout[data-callout="architecture"] {
  --callout-color: 66, 153, 225;
  --callout-icon: layers;
}

.callout[data-callout="pattern"] {
  --callout-color: 72, 187, 120;
  --callout-icon: code;
}

/* Improved mermaid diagrams */
.mermaid {
  text-align: center;
  background-color: var(--background-secondary);
  padding: 1em;
  border-radius: 5px;
}

/* Better code blocks */
pre[class*="language-"] {
  border-left: 3px solid var(--interactive-accent);
}
```

## Hotkeys Setup

Recommended custom hotkeys:
- `Cmd/Ctrl + Shift + D` → Open [[00-START-HERE|Start Here]]
- `Cmd/Ctrl + Shift + A` → Open [[ARCHITECTURE_SUMMARY|Architecture]]
- `Cmd/Ctrl + Shift + F` → Open [[FEATURE_MODULE_TEMPLATE|Feature Template]]

## Search Operators

Useful searches for this vault:
- `tag:#architecture` - All architecture docs
- `tag:#patterns` - All patterns
- `path:features` - Feature-specific docs
- `file:service` - All service examples

## Graph View Filters

Recommended filters:
1. **Architecture Only**: 
   - Tags: `#architecture`
   - Exclude: `#reference`

2. **Implementation Flow**:
   - Path: `patterns OR guides`
   - Tags: `#patterns OR #guides`

## Templates

Create `.obsidian/templates/feature-note.md`:

```markdown
---
tags: [feature, {{feature-name}}]
created: {{date}}
---

# {{title}}

## Overview

## Implementation

## Related
- [[FEATURE_MODULE_TEMPLATE|Feature Template]]
- [[{{related-feature}}]]

## Notes
```