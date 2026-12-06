# Technical Report Format

## Header and Reference

This document defines the mandatory seven-section structure for our Technical Report. The report must be an English PDF with a maximum length of 15 pages and must follow Entry Level Only evaluation criteria.

The requirements are referenced from **Section 6.4 of `Course_Project_Robot_Learning_from_Evaluation_Feedback.pdf`**.

## General Report Constraints

- **Format:** Submit a single PDF document.
- **Language:** Write the report in English only.
- **Page Limit:** The report must not exceed 15 pages.
- **Scope:** Follow Entry Level evaluation criteria only. Do not include Advanced Level or Leaderboard work.

## Detailed Seven-Section Outline

### Section 1: Task Description

Describe the selected manipulation task:

- Cup Stacking
- Cutlery Arrangement
- Toy Blocks Collection

Define the initial state, goal state, state space, action space, and success conditions.

### Section 2: Data Collection

Explain the data generation protocol and document whether the team used:

- State Machine
- Keyboard Teleoperation

Record the following dataset parameters:

- Episode count
- Frame rate
- Observation dimensions
- Any relevant collection settings or modifications

Include the Hugging Face Hub dataset URL.

### Section 3: Data Verification

Specify the chosen measurement axis:

- Object Poses
- Image Augmentations
- Object Properties

Document the Knowledge Representation specification by linking or describing the relevant `.ttl` file. Include data coverage verification logs generated with `scripts/store.py verify`.

### Section 4: Policy Training and Rollout Evaluation

Describe the selected model architecture:

- Diffusion Policy
- ACT
- GR00T

Document the training hyperparameters and the Isaac Sim setup. Report evaluation metrics, including:

- Success Rate
- Rollout plots
- Relevant before-and-after comparisons

Include the comparison store output generated with `scripts/store.py compare`.

### Section 5: Discussion and Lessons Learned

Analyze the following topics:

- Failure cases
- The impact of data coverage
- Technical and platform limitations
- Future improvements
- Key lessons and insights

### Section 6: Work Distribution

Explicitly list the individual contributions of all 6 team members. Give each member a percentage of the total contribution. The percentages must sum to exactly 100%.

### Section 7: Resources and References

Provide the following resources:

- Team GitHub Repository: `poeyjeong/physical-ai26-course-project`
- Hugging Face datasets
- Hugging Face models
- Citations for external libraries
- Citations for external papers