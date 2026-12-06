# Experiment C — End-to-End Functional Test Cases

Brief requirement: at least 10 test cases covering upload, review, cited Q&A,
diagnosis, recommendation, task tracking and access control, with outcomes and
fixes recorded. All cases are automated in `tests/test_api.py` (14 cases).

| # | Case | Test | Expected | Result |
|---|------|------|----------|--------|
| 1 | Anonymous student login | `test_login_creates_student` | token issued, role student | PASS |
| 2 | Teacher account via prefix | `test_login_teacher_role` | `/logs` accessible | PASS |
| 3 | Student cannot upload (403) | `test_upload_requires_teacher` | 403 | PASS |
| 4 | Invalid discipline tag rejected | `test_upload_invalid_tags_rejected` | 400 | PASS |
| 5 | Empty knowledge points rejected | `test_upload_empty_kps_rejected` | 400 | PASS |
| 6 | Pending resource not searchable; approved is | `test_upload_pending_not_searchable_then_approved_searchable` | abstain before, cited answer after | PASS |
| 7 | Q&A abstains on empty KB | `test_qa_abstains_no_kb` | abstained | PASS |
| 8 | Quiz submission updates profile | `test_quiz_submit_updates_profile` | level advanced, profile persisted | PASS |
| 9 | Recommendations ranked with breakdown | `test_recommendations_ranked` | sorted desc, breakdown present | PASS |
| 10 | Task completion idempotent | `test_task_complete_idempotent` | second call recorded=false | PASS |
| 11 | Task history listing | `test_task_list_returns_completed` | completed task listed with title | PASS |
| 12 | Logs teacher-only | `test_logs_teacher_only` | student 403, teacher 200 | PASS |
| 13 | Invalid token rejected | `test_bad_token_401` | 401 | PASS |
| 14 | Rejected resource never indexed | `test_review_reject_never_indexed` | Q&A still abstains | PASS |

Fixes recorded during development: chromadb 1.5.x API adjustments (collection
naming, where-clause shape, embedding-function protocol, list metadata), and
Windows system-proxy bypass for localhost clients (`trust_env=False`).
