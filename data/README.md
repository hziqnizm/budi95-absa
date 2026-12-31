# Data

4,269 public TikTok comments about BUDI95, posted between 22 September 2025 and 11 April 2026.

| File | Rows | Content |
|---|---|---|
| `raw/comments.csv` | 4,269 | Every collected comment with the month it was posted. 119 rows have no text |
| `processed/aspect_corpus.csv` | 3,583 | Cleaned comments used for TF-IDF and LDA |
| `processed/lda_vocabulary.txt` | 500 | The terms used by LDA, fixed so that the topics come out the same on every machine |
| `labelled/budi95_dataset.csv` | 2,999 | Final labels. This file trains and tests the models |
| `labelled/human_verification.csv` | 2,999 | First label (`aspect`, `sentiment`) next to the checked label (`aspect_checking`, `sentiment_checking`) |

## How the labels were made

1. Empty comments, duplicates and comments shorter than four words were removed.
2. A large language model suggested an aspect and a sentiment for each comment.
3. Every suggestion was checked by hand with the [annotation guideline](../docs/annotation_guideline.txt). Comments without a clear label were removed, and at least one label was corrected on 2,084 of the 2,999 that remained.

## Privacy

- Usernames, user IDs, profile pictures and links to profiles and videos are not included.
- Mentions of 81 accounts were replaced with `@user1` to `@user81`.
- Only the month is given, not the exact time.
- Names that a commenter typed as normal text, such as those of politicians, were left in place.

## Use of the comments

The comments were written by TikTok users and remain theirs, so the MIT License of this repository does not cover them. They are shared for research and learning only. Please do not use them to find or contact the people who wrote them.

If you wrote one of these comments and want it removed, tell me in the **Issues** tab of this repository and I will delete it from the dataset.
