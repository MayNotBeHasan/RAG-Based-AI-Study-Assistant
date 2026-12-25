# AI Assistant Evaluation

Measured on the three supplied PDFs with local MiniLM and FLAN-T5. Correctness requires every reference sentence to appear in the answer. Source accuracy requires exactly the reference pages to be cited. For absent questions, both measures require abstention and no citation. These strict checks can miss valid paraphrases.

- direct: correctness 10/10, source accuracy 10/10, mean latency 392.4 ms.
- multi: correctness 5/5, source accuracy 5/5, mean latency 1659.0 ms.
- absent: correctness 5/5, source accuracy 5/5, mean latency 211.5 ms.
- all: correctness 20/20, source accuracy 20/20, mean latency 663.8 ms.
- Unsupported questions declined: 5/5.

Latency includes retrieval and generation. The first request can include model loading. Results depend on hardware and cache state. Review failures below.

## 1. What does supervised learning use?

Type: direct | Correct: True | Source accurate: True | Latency: 746.56 ms

Answer: Supervised learning uses labeled examples to learn a mapping from inputs to targets. [Machine-Learning.pdf, p. 1]

Expected: Supervised learning uses labeled examples to learn a mapping from inputs to targets.

## 2. What percentage is used for training in the classroom dataset?

Type: direct | Correct: True | Source accurate: True | Latency: 255.55 ms

Answer: The classroom dataset uses 70 percent for training, 15 percent for validation, and 15 percent for testing. [Machine-Learning.pdf, p. 1]

Expected: The classroom dataset uses 70 percent for training, 15 percent for validation, and 15 percent for testing.

## 3. When does early stopping end training?

Type: direct | Correct: True | Source accurate: True | Latency: 300.6 ms

Answer: Early stopping ends training when validation performance stops improving. [Machine-Learning.pdf, p. 2]

Expected: Early stopping ends training when validation performance stops improving.

## 4. What does the F1 score combine?

Type: direct | Correct: True | Source accurate: True | Latency: 481.42 ms

Answer: The F1 score is the harmonic mean of precision and recall. [Machine-Learning.pdf, p. 3]

Expected: The F1 score is the harmonic mean of precision and recall.

## 5. How is the arithmetic mean calculated?

Type: direct | Correct: True | Source accurate: True | Latency: 497.12 ms

Answer: The arithmetic mean is the sum of observations divided by their count. [Statistics.pdf, p. 1]

Expected: The arithmetic mean is the sum of observations divided by their count.

## 6. Is the median sensitive to extreme values?

Type: direct | Correct: True | Source accurate: True | Latency: 412.26 ms

Answer: The median is less sensitive to extreme values than the mean. [Statistics.pdf, p. 1]

Expected: The median is less sensitive to extreme values than the mean.

## 7. What denominator does sample variance use?

Type: direct | Correct: True | Source accurate: True | Latency: 307.94 ms

Answer: The sample variance divides the sum of squared deviations by n minus one. [Statistics.pdf, p. 2]

Expected: The sample variance divides the sum of squared deviations by n minus one.

## 8. Is a Python list mutable?

Type: direct | Correct: True | Source accurate: True | Latency: 377.45 ms

Answer: A Python list is an ordered mutable sequence. [Python-Basics.pdf, p. 1]

Expected: A Python list is an ordered mutable sequence.

## 9. What must dictionary keys be?

Type: direct | Correct: True | Source accurate: True | Latency: 282.82 ms

Answer: Dictionary keys must be hashable. [Python-Basics.pdf, p. 2]

Expected: Dictionary keys must be hashable.

## 10. What keyword does a generator function use?

Type: direct | Correct: True | Source accurate: True | Latency: 261.99 ms

Answer: A generator function uses yield to produce values lazily. [Python-Basics.pdf, p. 3]

Expected: A generator function uses yield to produce values lazily.

## 11. How does the training split update the model and when does early stopping end training?

Type: multi | Correct: True | Source accurate: True | Latency: 1099.16 ms

Answer: The training split updates model parameters, while the validation split guides model selection. [Machine-Learning.pdf, p. 1]  Early stopping ends training when validation performance stops improving. [Machine-Learning.pdf, p. 2]

Expected: The training split updates model parameters, while the validation split guides model selection. Early stopping ends training when validation performance stops improving.

## 12. How can overfitting be reduced and what does the F1 score combine?

Type: multi | Correct: True | Source accurate: True | Latency: 1806.89 ms

Answer: Regularization and early stopping can reduce overfitting. [Machine-Learning.pdf, p. 2]  The F1 score is the harmonic mean of precision and recall. [Machine-Learning.pdf, p. 3]

Expected: Regularization and early stopping can reduce overfitting. The F1 score is the harmonic mean of precision and recall.

## 13. Why is the median less sensitive to extreme values and how is sample variance calculated?

Type: multi | Correct: True | Source accurate: True | Latency: 1561.59 ms

Answer: The median is less sensitive to extreme values than the mean. [Statistics.pdf, p. 1]  The sample variance divides the sum of squared deviations by n minus one. [Statistics.pdf, p. 2]

Expected: The median is less sensitive to extreme values than the mean. The sample variance divides the sum of squared deviations by n minus one.

## 14. What units does standard deviation have and how is standard error calculated?

Type: multi | Correct: True | Source accurate: True | Latency: 1498.71 ms

Answer: Standard deviation has the original units of the observations. [Statistics.pdf, p. 2]  The standard error of the sample mean is the sample standard deviation divided by the square root of the sample size. [Statistics.pdf, p. 3]

Expected: Standard deviation has the original units of the observations. The standard error of the sample mean is the sample standard deviation divided by the square root of the sample size.

## 15. How does a Python list differ from a tuple and how does a generator produce values?

Type: multi | Correct: True | Source accurate: True | Latency: 2328.72 ms

Answer: A Python list is an ordered mutable sequence. [Python-Basics.pdf, p. 1]  A Python tuple is an ordered immutable sequence. [Python-Basics.pdf, p. 1]  a generator produces values on demand during iteration [Python-Basics.pdf, p. 3]

Expected: A Python list is an ordered mutable sequence. A Python tuple is an ordered immutable sequence. A generator produces values on demand during iteration.

## 16. What is the classroom learning rate?

Type: absent | Correct: True | Source accurate: True | Latency: 212.83 ms

Answer: I could not find this in the selected documents.

Expected: Decline.

## 17. What is the maximum Python recursion depth?

Type: absent | Correct: True | Source accurate: True | Latency: 215.03 ms

Answer: I could not find this in the selected documents.

Expected: Decline.

## 18. What is the capital of France?

Type: absent | Correct: True | Source accurate: True | Latency: 215.79 ms

Answer: I could not find this in the selected documents.

Expected: Decline.

## 19. Who invented the Python programming language?

Type: absent | Correct: True | Source accurate: True | Latency: 207.78 ms

Answer: I could not find this in the selected documents.

Expected: Decline.

## 20. What is the current price of gold?

Type: absent | Correct: True | Source accurate: True | Latency: 205.98 ms

Answer: I could not find this in the selected documents.

Expected: Decline.
