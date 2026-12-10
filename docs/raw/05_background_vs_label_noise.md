# First idea: background change vs. noisy PlantDoc labels

**Question.** When a model trained on PlantVillage scores lower on PlantDoc, how much of the drop comes from the new backgrounds, and how much from wrong or doubtful PlantDoc labels?

This is a design for two separate tests, not an evaluation protocol. Status at 10 December 2026: the color and segmented CNNs have been trained and evaluated on validation, and validation Grad-CAM panels and border ratios have been computed. The closed PlantDoc test set has not been scored.

> Status update (10 December 2026): B0 and B1 have run on validation (0.0541 and 0.7263). The color CNN (0.9884) and segmented CNN (0.9706) have run on validation with Grad-CAM diagnostics (border ratios 0.4892 and 0.4203). The field parts remain pending because the closed test set is scored once, at the end. See `08_week9_response.md` and `10_cnn_results.md`.

## 1. Background

- **Two training versions.** Train the same model twice on the same leaf-grouped PlantVillage split:
  - once on the color images (`raw/color`);
  - once on the background-removed images (`raw/segmented`). Every one of our 17,080 color images has a segmented counterpart, matched by file stem plus the `_final_masked` suffix, checked against the audited commit.

  Test both on the same cleaned PlantDoc set. A smaller drop for the segmented model would be evidence that the model is sensitive to background cues. In Mohanty et al. (2016), the best model on one of their two external sets was trained on segmented images. Ahmad et al. (2023) found that removing the background from field training images improved generalization for corn.
- **Grad-CAM.** On a sample of lab and field images per class, check whether the model looks at the leaf or at the background.
- **Caveats.**
  - Noyan (2022) showed that removing the background does not remove capture bias, such as blur, from the leaf itself. Use the comparison as evidence about background sensitivity and account for capture bias when interpreting it.
  - Segmented PlantVillage images have a black background (checked on a sample), while PlantDoc images have natural ones. The segmented model still meets a new background at test time. Ahmad et al. (2023) saw this kind of mismatch: their PlantVillage-trained models could not recognize northern leaf blight on field images with a black background.

**PlantDoc stays closed.** PlantDoc is never used for training, hyperparameters, thresholds, or to choose between color and segmented inputs. Both versions are reported as an experiment, each with its own PlantDoc score and confidence interval. Neither is selected because it scores better on PlantDoc.

## 2. Label noise

- **Per-image record.** The duplicate and non-photo review is recorded in `data/processed/04_plantdoc_cleaning_log.csv`. It confirms no diagnosis; it only removes repeated source photos and non-photographs. A separate label review records who checked each image and assigns a status:
  - **correct:** one disease, label confirmed;
  - **wrong:** another class, another crop, or several diseases;
  - **unusable:** no usable leaf or symptom evidence.
- **Sample and reviewers.** The review covers 200 of the 868 retained images, stratified by class and original split, with at least 10 images per shared class overall and every available image in any split stratum smaller than 10. Armin Memisevic and Muhammed Pasic review independently, without seeing the original labels. Emin Hadziabdic prepares the sample and adjudicates disagreements.
- **Agreement.** Report percent agreement and Cohen's kappa over the three outcomes, with a bootstrap confidence interval. Kappa is computed before adjudication. A kappa below 0.40 means the labels are too unstable for a confident per-class claim and the result is reported as inconclusive.
- **Two scores.** The headline is macro-F1 on the closed PlantDoc test set. As a secondary analysis of label noise, also report macro-F1 on the full cleaned set and on the subset both reviewers agree is correct. A higher score on the agreed subset is consistent with label noise, but those photos may also be easier. Comparing the same photos under their original and independently reviewed labels would help separate these effects.
- **Agreement check.** Singh et al. (2020) state that some images may be wrongly labeled, and that tomato bacterial spot and Septoria look similar. The review is designed to measure that noise rather than assume it away.

## 3. What remains

Other field conditions include lighting, angle, several leaves, resolution, and capture bias. Report any remaining gap as unexplained.

**Risk.** The agreed subset and some classes will be small (PlantDoc has 52 to 132 images per class after cleaning). The bootstrap confidence intervals may overlap, and the result may be inconclusive. If so, we report that.
