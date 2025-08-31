# Update Linear Issues from Markdown Files

This command helps you update Linear issues using markdown files that contain detailed specifications.

## Usage Patterns

### Individual Issue Update
When given a specific issue ID and markdown file:
```bash
tp update BE-50 --description "$(cat path/to/BE-50.md)"
```

### Bulk Update from Directory
When given a directory containing markdown files named with issue IDs:

1. **List the files** to understand the pattern:
   ```bash
   ls docs/linear-issues/some-feature/
   ```
   Expected: `BE-49.md`, `BE-50.md`, `BE-51.md`, etc.

2. **Update all at once** using command chaining:
   ```bash
   tp update BE-50 --description "$(cat docs/path/BE-50.md)" && \
   tp update BE-51 --description "$(cat docs/path/BE-51.md)" && \
   tp update BE-52 --description "$(cat docs/path/BE-52.md)"
   ```

## Automation Steps

When the user says "update issues from markdown in [directory]":

1. **Check the directory structure**:
   ```bash
   ls [directory_path]
   ```

2. **Identify the pattern** - files should be named like `[ISSUE-ID].md`

3. **Extract issue IDs** from filenames and create bulk update command:
   ```bash
   for file in [directory]/*.md; do
     issue_id=$(basename "$file" .md)
     tp update "$issue_id" --description "$(cat "$file")"
   done
   ```

4. **Use TodoWrite** to track progress if updating multiple issues

## Examples

### Finance Tracker MVP Update
```bash
# Directory: docs/linear-issues/finance-tracker-mvp/
# Files: BE-49.md, BE-50.md, BE-51.md, etc.

tp update BE-49 --description "$(cat docs/linear-issues/finance-tracker-mvp/BE-49.md)" && \
tp update BE-50 --description "$(cat docs/linear-issues/finance-tracker-mvp/BE-50.md)" && \
tp update BE-51 --description "$(cat docs/linear-issues/finance-tracker-mvp/BE-51.md)"
```

### Authentication Feature Update
```bash
# Directory: docs/linear-issues/auth-system/
# Files: BE-100.md, BE-101.md, BE-102.md

for file in docs/linear-issues/auth-system/*.md; do
  issue_id=$(basename "$file" .md)
  echo "Updating $issue_id..."
  tp update "$issue_id" --description "$(cat "$file")"
done
```

## Best Practices

1. **Always verify** the directory contents first with `ls`
2. **Check issue status** with `tp context` before bulk updates
3. **Use TodoWrite** to track progress for more than 3 issues
4. **Test with one file first** if unsure about the format
5. **Use command chaining** (`&&`) for sequential updates
6. **Consider using a loop** for large batches (10+ files)

## Error Handling

- If `tp update` fails, the issue might not exist or access might be denied
- If markdown file is too large, Linear might truncate the description
- Always check the Linear web interface to verify updates were successful

## Command Structure

The basic pattern is always:
```bash
tp update [ISSUE-ID] --description "$(cat [MARKDOWN-FILE-PATH])"
```

Where:
- `[ISSUE-ID]` matches the filename without `.md` extension
- `[MARKDOWN-FILE-PATH]` is the full path to the markdown file
- The `$(cat ...)` construct reads the entire file content as the description
