# Story UI designs

[English Learning · Product UI · Stories S01–S07](https://stitch.withgoogle.com/projects/3772675253905184894) is the shared Stitch project. The [design system](DESIGN.md) records its colors, typography, layout, and control conventions. The Stitch design system resource is `assets/7c27fb2199a141938e57363d95a56415`.

## Find the design from a ticket

Use the canvas title format `Story ID · feature-slug · Screen or state`. Keep the feature slug when adding another Story to the same feature. For example, S01 and S02 share `gemma-voice`. For a new state, add a screen under the same feature and Story with a state-specific title.

Put the Story ID, feature slug, and Stitch screen resource in the UI or frontend Dev Task. Link the Story from its Dev Tasks and Subtasks. Keep the final ticket ID independent from the Story reference so branches can follow `voice-<ticket-id>`.

Update the existing screen for changes to the same behavior. Add a separate screen when the visible state or its acceptance criteria differ. Update [DESIGN.md](DESIGN.md) when a shared token or interaction convention changes.

## Story screen references

Open the Stitch project and find the screen by its canvas title. Use the resource ID in ticket metadata so the reference survives a title change. These are desktop design references. Dedicated mobile and extra state frames can be added under the same feature slug.

| Story | Stitch canvas title | Stitch screen resource |
|---|---|---|
| Trò chuyện với Gemma Voice | `S01 · gemma-voice · Conversation` | `projects/3772675253905184894/screens/9102c9c6021f4989a8eb1ba9db5182a7` |
| Nói tự nhiên và tiếp tục phiên voice | `S02 · gemma-voice · Reconnecting` | `projects/3772675253905184894/screens/a95c783a25994268b956218a7efc08b1` |
| Shadowing theo video | `S03 · shadowing · YouTube practice` | `projects/3772675253905184894/screens/bcf9bbccd3a341cb86207ede48852796` |
| Học và ôn từ vựng theo mục tiêu | `S04 · vocabulary · Study and review` | `projects/3772675253905184894/screens/383cb6e4e9be463aa88c8c1ca08b197c` |
| Đưa sách vào thư viện tài liệu | `S05 · textbook-library · Upload and select pages` | `projects/3772675253905184894/screens/a0ae1ab91ac1451ba9bfcb641ba269b1` |
| Tạo bài giảng theo chương sách | `S06 · lesson-authoring · Draft and review` | `projects/3772675253905184894/screens/ad16ff92cf2c467a95567d974ea088b1` |
| Học lần lượt theo giáo trình | `S07 · course-study · Study by chapter` | `projects/3772675253905184894/screens/f17651b80f204ad7a77f1e572d9bc72d` |

S01 and S02 use the same voice feature and screen structure. S02 is the reconnecting reference. S05, S06, and S07 use the same sample textbook and chapter so upload, authoring, and study can be reviewed as one flow.
