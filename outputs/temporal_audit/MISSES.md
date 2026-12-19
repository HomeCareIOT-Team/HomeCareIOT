# Review of the ten missed Dataset 1 falls

I reviewed time-stamped images sampled across each clip at about three frames per second and compared them with a v4 replay targeting 2.7 FPS at 320 input size. Brief events can occur between samples. Approximate onset times below come from this visual review. The clip labels were supplied by the dataset. They do not specify the start of the fall.

| Clip | Approx. onset (s) | What appears in the video | What blocked the v4 alert |
|---|---:|---|---|
| 09 | 1.0 | A forward fall toward the camera ends near the bottom edge. | Three successive missing detections, then a weak new ID. No scored window. |
| 25 | 1.7 | The person descends into the near foreground and partly leaves the frame. | ID 1 ended at the drop. Only two early scores, maximum 0.001. Later IDs were fragmented. |
| 31 | 7.3 | The seated person falls from a bed onto the floor. | The same track persisted. Only the last score exceeded 0.5 (0.508), too late for two votes. |
| 34 | 10.0 | An upright person falls sideways just before the clip ends. | A gap and ID change occur. A rule trigger and 0.611 score coincide on the final sample. No second vote. |
| 48 | 1.3 | The person drops sideways to the floor. | Three missed samples separated IDs 1 and 4. Scores reached 0.773 after reacquisition, with no retained upright transition. |
| 51 | 1.3 | A bent person goes down across a bed. | A gap and ID change occur. Even with motion evidence, the maximum score was 0.433. |
| 53 | 1.3 | The person moves away from the bed and down to the foreground. | A temporal trigger survived the ID change, but the highest score was 0.457. |
| 58 | 1.3 | A seated person tips backward onto a bed in a backlit scene. | Lost detections, weak tracks and repeated confirmation failures left just one score (0.019), before the collapse was complete. |
| 63 | 1.7 | The person tips sideways onto a bed. The upper body is close to the top boundary. | A pending transition was interrupted. The replacement ID remained below the 0.45 entry threshold until the last frame. |
| 71 | 2.0 | A seated person slumps forward and remains folded over. | The track persisted and motion passed the rule, but the forest peaked at 0.108. Review whether this type of slump should trigger a care alert. |

CSV files in this folder log each processed frame, with a row per detection, blank fields for unavailable measurements, and all 17 keypoint confidences when available. The visible count uses 0.25. The score is the holdout forest's output. The confidence column is the person detector score. The JPGs are local review sheets. Keep them private.

The first priority is continuity during the drop. A lower threshold alone cannot restore an absent pose, reconstruct the history of a new track, or create another frame at the end of a clip. Camera perspective and lighting are observations here. Their causal effects were not isolated.
