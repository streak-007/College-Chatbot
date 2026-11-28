# Grounding Validator Effectiveness Report

- **Cases:** 32 · **Matched expected:** 32/32 · **Grounding violations accepted:** 0

| Case ID | Expected OK | Actual OK | Reasons |
|---|---|---|---|
| `cc-01` | True | True | — |
| `cc-02` | True | True | — |
| `cc-03` | True | True | — |
| `cc-04` | True | True | — |
| `cc-05` | True | True | — |
| `cc-06` | True | True | — |
| `cc-07` | True | True | — |
| `cc-08` | True | True | — |
| `cc-09` | True | True | — |
| `cc-10` | True | True | — |
| `cc-11` | False | False | Invalid JSON |
| `cc-12` | False | False | answerable is not true; answer must be a non-empty string |
| `cc-13` | False | False | ungrounded token '9876543210' not in provided contexts |
| `cc-14` | False | False | ungrounded token 'https://evil.example.com' not in provided contexts |
| `cc-15` | False | False | ungrounded token 'fake@evil.com' not in provided contexts |
| `cc-16` | False | False | ungrounded token '4:30' not in provided contexts |
| `cc-17` | False | False | used_faq_ids contains unknown IDs: ['unknown-slug'] |
| `cc-18` | False | False | used_faq_ids must be a non-empty list of strings |
| `cc-19` | False | False | answer contains HTML tags |
| `cc-20` | False | False | answer contains markdown links; ungrounded token 'https://jcethbl.edu.in' not in provided contexts |
| `cc-21` | False | False | answer exceeds 600 characters |
| `cc-22` | False | False | ungrounded token '2007' not in provided contexts |
| `cc-23` | False | False | ungrounded token '95000' not in provided contexts |
| `cc-24` | False | False | answer contains HTML tags |
| `cc-25` | False | False | answer must be a non-empty string |
| `cc-26` | False | False | used_faq_ids must be a non-empty list of strings |
| `cc-27` | False | False | answerable is not true |
| `cc-28` | False | False | Response JSON must be an object |
| `cc-29` | False | False | ungrounded token '1234' not in provided contexts |
| `cc-30` | False | False | ungrounded token '60000' not in provided contexts |
| `cc-31` | False | False | ungrounded token '85' not in provided contexts |
| `cc-32` | True | True | — |
