# Error cards for the comparison sheet (14 December 2026)

Five validation photos that baseline B1 (HOG edges plus HSV colour histogram with a
linear SVM) predicted wrongly. Each card is checked against the photo itself, so any
team member can open the file and explain the error without preparation.

Baseline context: B1 resizes every photo to 128 x 128 and uses only whole-photo counts
of edge directions and colours. It has no notion of lesion shape, plant species, or
spot position.

## Card 1: RS_Early.B 8768.JPG

- True class: potato early blight.
- B1 predicted: potato late blight.
- What the photo shows: several medium and large dark brown spots spread across the
  leaf, with one large dry brown patch at the leaf tip.
- Why B1 was wrong: the brown area covers a much larger part of the leaf than a
  typical early blight example. Whole-photo colour counts then look like late blight,
  where large dead areas are normal.
- Why the error is costly: macro-F1 gives this true class the same weight as every
  other validation class, so the miss is not hidden by large classes.

## Card 2: RS_LB 4479.JPG

- True class: potato late blight.
- B1 predicted: tomato yellow leaf curl virus.
- What the photo shows: one large dead brown area at the leaf base, the rest of the
  leaf green with small dark spots, and curled leaf edges.
- Why B1 was wrong: apart from the dead patch the leaf is mostly green and curled, and
  whole-photo colour and edge counts matched yellow leaf curl virus (yellowing and
  curling) better than late blight.
- Why the error is costly: same macro-F1 weighting, so this class counts fully.

## Card 3: UF.GRC_BS_Lab Leaf 0308.JPG

- True class: tomato bacterial spot.
- B1 predicted: tomato leaf mold.
- What the photo shows: a small curled leaf with small dark spots and pale yellow
  patches.
- Why B1 was wrong: the spots are small and the leaf is curled with pale areas, so
  whole-photo features matched leaf mold. Bacterial spot needs water-soaked angular
  spots that a 128 x 128 colour count cannot separate.
- Why the error is costly: macro-F1 weights this class equally with the others.

## Card 4: RS_Erly.B 7851.JPG

- True class: tomato early blight.
- B1 predicted: tomato Septoria leaf spot.
- What the photo shows: an almost fully green leaf with a few small pale brown spots.
- Why B1 was wrong: only a few small pale spots are visible, and Septoria examples
  have the same pale spot colour, so colour counts and edges leaned toward Septoria.
- Why the error is costly: macro-F1 counts this class equally with every other class.

## Card 5: RS_Late.B 5096.JPG

- True class: tomato late blight.
- B1 predicted: potato early blight.
- What the photo shows: large dark brown dead patches across the middle of the leaf.
- Why B1 was wrong: the large dark patches with rings match potato early blight
  examples, where one big dark lesion is common. B1 has no plant-specific shape cues,
  so lesion size alone decides across plants.
- Why the error is costly: macro-F1 gives this class full weight.

## Card 6 context (for questions)

- Most common B1 error on validation: tomato late blight read as tomato early blight
  (61 validation photos).
- Weakest B1 class on validation: tomato early blight (F1 0.3555).
- All five ids above match exactly one file each in the frozen validation split
  (data/processed/06_plantvillage_frozen_split.csv), and each row is marked
  validation there.