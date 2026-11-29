# Story UI designs

[English Learning · Product UI](https://stitch.withgoogle.com/projects/3772675253905184894) holds the eleven Modern Editorial screens below. The [design system](DESIGN.md) records colors, typography, layout and control conventions. The design system asset on the canvas is `assets/433f3e84c54343b7b592ad5037d17b68`. The earlier Quiet Workspace asset remains available for reference.
## Find the design from a ticket

Use the canvas title format `Story ID · feature-slug · Screen or state`. Keep the feature slug when adding another Story to the same feature. For example, S01 and S02 share `gemma-voice`. For a new state, add a screen under the same feature and Story with a state-specific title.

Put the Story ID, feature slug, and Stitch screen resource in the UI or frontend Dev Task. Link the Story from its Dev Tasks and Subtasks. Keep the final ticket ID independent from the Story reference so branches can follow `voice-<ticket-id>`.

Update the existing screen for changes to the same behavior. Add a separate screen when the visible state or its acceptance criteria differ. Update [DESIGN.md](DESIGN.md) when a shared token or interaction convention changes.

## Story screen references

Open the Stitch project and find the screen by its canvas title. Use the resource ID in ticket metadata so the reference survives a title change. These are desktop design references. Dedicated mobile and extra state frames can be added under the same feature slug.

| Story | Stitch canvas title | Stitch screen resource |
|---|---|---|
| S01 | `S01 · gemma-voice · Conversation` | `projects/3772675253905184894/screens/3b651ae950a342fc8debe6d6c25ffff9` |
| S02 | `S02 · gemma-voice · Reconnecting` | `projects/3772675253905184894/screens/7dbaafb6a93b4938bad94fee548dc635` |
| S03 | `S03 · shadowing · YouTube practice` | `projects/3772675253905184894/screens/64bafc49c161454296912e313643523a` |
| S04 | `S04 · vocabulary · Study and review` | `projects/3772675253905184894/screens/63089412518345ad980dcdac60929a52` |
| S05 | `S05 · textbook-library · Upload and select pages` | `projects/3772675253905184894/screens/50682872e9454763b11a9b132637fea5` |
| S06 | `S06 · lesson-authoring · Draft and review` | `projects/3772675253905184894/screens/eebe6c730eaa491799d914872cab1e34` |
| S07 | `S07 · course-study · Study by chapter` | `projects/3772675253905184894/screens/373f9963f2bd4155b74a02554d5fbdba` |
| S08 | `S08 · dashboard · Home overview` | `projects/3772675253905184894/screens/a5f27e46710d4f4ebcfc4accaa40d55e` |
| S09 | `S09 · shadowing-library · Video list & URL input` | `projects/3772675253905184894/screens/ebc0c53cb9bb478784f949e12d8152b1` |
| S10 | `S10 · vocabulary-list · Word bank & decks` | `projects/3772675253905184894/screens/bb4ba4b9cecd49b5956e22c137aeb53e` |
| S11 | `S11 · session-summary · Practice recap` | `projects/3772675253905184894/screens/ed553a8efaa14906a39b155f763bdfa7` |

S01 and S02 use the same voice feature and screen structure. S02 is the reconnecting reference. S05, S06, and S07 use the same sample textbook and chapter so upload, authoring, and study can be reviewed as one flow.

## Verification

The coordinator verified the eleven canvas instances and exported HTML in Stitch. All eleven designs show the same navigation labels in the same order. Desktop and narrow layouts still require browser verification in the application.

## Route and data prerequisites

Canvas names and slugs remain the same. The planned routes and the real data
required before a screen can ship are in [SCREEN-PREREQUISITES.md](SCREEN-PREREQUISITES.md).
Counts used in Stitch (25/42 cards, 3/8 lessons, 8/24 sentences) are fixtures,
not production values.
