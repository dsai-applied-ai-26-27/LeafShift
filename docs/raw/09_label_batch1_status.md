# PlantDoc label review batch 1: status and matched-class derivation

## Status

Batch 1 is complete. All 50 photos were reviewed independently by both reviewers, and all 8 disagreements were adjudicated by the coordinator. The coordinator only filled the adjudicated outcome on disagreement rows, by design, because agreed rows need no adjudication. The batch contains 45 photos from the PlantDoc train part and 5 photos from the test part of the cleaned set.

Reviewer agreement before adjudication was 84.0 percent (42 of 50 rows), with Cohen's kappa 0.6721. After adjudication the final outcomes are 23 correct and 27 wrong. In the agreed subset of 42 rows, the joint outcome is 17 correct and 25 wrong. The 8 adjudicated disagreements ended as 6 correct and 2 wrong.

## Matched-class derivation

The derivation compares the class named in the reviewer notes (the visual match) with the original PlantDoc label from the key file, mapped to the shared class name. A named matched class exists on 24 of the 50 rows. On the remaining rows the notes describe uncertainty without naming one class, so those rows cannot enter the matched-class count.

On the 17 agreed rows that have a named matched class, the matched class equals the original label on 12 rows and differs on 5 rows. The 5 differing rows are LR-013 (original tomato bacterial spot, matched tomato Septoria leaf spot), LR-023 (original potato late blight, matched potato early blight), LR-026 (original potato early blight, matched tomato late blight), LR-043 (original tomato bacterial spot, matched tomato Septoria leaf spot), and LR-050 (original potato early blight, matched potato late blight). All five mismatches sit inside visually confusable disease pairs.

On all 24 rows with a named matched class, the first named match equals the original label on 16 rows. The disagreements show why the first named match is not used alone: on LR-022 the first note matches the original label but adjudication still judged the label wrong, and on LR-031 and LR-035 the first note differs from the original label but adjudication judged it correct. The adjudicated outcome, made by looking at the photo, is therefore the final label for those rows.

## Interpretation and limits

The final outcome counts (23 correct, 27 wrong) describe reviewer judgments made by visual matching against labeled examples. The reviewers are not biologists, so these counts are a label-quality signal, not ground truth. The wrong outcomes also include photos that are collages, show several leaves or several patterns, show another crop, or are low quality scans, as the notes record. Those problems affect field photos independently of whether the disease name is right.

The agreed subset of 42 rows is the defensible high-confidence subset for the final report check, because both reviewers reached the same judgment independently. Within the smaller named subset, 12 of 17 matched classes agree with the original label. The final report will state both numbers with this limitation instead of presenting either as an exact label error rate.

## Next step

No further reviewing is needed for batch 1. The remaining work is optional expansion toward the planned 200 reviewed photos if time allows before 4 January, and the agreed-subset check in the final report using the counts above. The closed test labels are not changed by this review.
