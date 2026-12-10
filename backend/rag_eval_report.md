# RAG retrieval evaluation

Embedding model: `intfloat/multilingual-e5-small` · top-k = 5 · building: Gulshan Heights

| # | Question | Expected | Top result | Rank |
|---|---|---|---|---|
| 1 | What is the monthly maintenance fee? | Bylaws 2023, page 1 | Minutes 10 Oct 2026, page 1 | 5 |
| 2 | What is the late fee if I pay after the 10th? | Bylaws 2023, page 2 | Bylaws 2023, page 2 | 1 |
| 3 | Kitchen ka tap leak ho raha hai, repair kis ki zimmedari hai? | Bylaws 2023, page 3 | Bylaws 2023, page 3 | 1 |
| 4 | Who pays for repairs of the main water riser? | Bylaws 2023, page 3 | Bylaws 2023, page 3 | 1 |
| 5 | Can I park a second car? | Bylaws 2023, page 4 | Bylaws 2023, page 4 | 1 |
| 6 | Can residents order their own water tanker into the underground tank? | Bylaws 2023, page 5 | Bylaws 2023, page 5 | 1 |
| 7 | Kya pets allowed hain building mein? | Bylaws 2023, page 6 | Bylaws 2023, page 6 | 1 |
| 8 | What did the committee decide about water tanker charges in the August meeting? | Minutes 12 Aug 2026, page 1 | Minutes 12 Aug 2026, page 1 | 1 |
| 9 | Which company got the lift maintenance contract? | Minutes 12 Aug 2026, page 2 | Minutes 12 Aug 2026, page 2 | 1 |
| 10 | Maintenance fee kab se barh rahi hai aur kitni hogi? | Minutes 10 Oct 2026, page 1 | Minutes 12 Aug 2026, page 2 | 2 |

**hit@1: 8/10 (80%) · hit@5: 10/10 (100%)**