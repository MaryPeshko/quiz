# Frontend Button Layout

On every page with physical-control actions, display controls in a fixed 2×2 grid matching the panel:

| Key / input | Position |
| --- | --- |
| `1` / `b1` | row 1, column 1 |
| `2` / `b2` | row 1, column 2 |
| `3` / `b3` | row 2, column 1 |
| `4` / `b4` | row 2, column 2 |

Place controls by logical input, never by filtered-array order. Inactive controls leave empty, non-interactive positions; they must not shift others. For example, `b3` stays at row 2, column 1 even when other buttons are absent. Bind actions to their assigned inputs, not visual indices; labels may vary.

Use the same style and color as the start-screen buttons on every page. Implement with a fixed 2×2 grid or explicit positions.

**Acceptance:** all pages preserve the mapping and style; inactive slots remain empty; removing `b4` never moves `b3`.