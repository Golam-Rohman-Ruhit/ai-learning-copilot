"""Generate the case-task bank (60 case tasks across all knowledge points).

Usage: python scripts/generate_cases.py

Writes data/seed/cases/*.md and appends case entries to data/seed/manifest.json
(idempotent — rerunning adds nothing). All cases are v0.1, for teacher review.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.config import PROJECT_ROOT  # noqa: E402

CASES_DIR = PROJECT_ROOT / "data" / "seed" / "cases"
MANIFEST_PATH = PROJECT_ROOT / "data" / "seed" / "manifest.json"

# (id, title, discipline, level, knowledge_points, scenario, tasks)
CASES = [
    # meteorology-geoscience — foundation
    ("m-f-01", "Case: Explain the Atmosphere Layers to a Friend", "meteorology-geoscience", "foundation", ["atmosphere-basics"],
     "A friend who never studied meteorology asks why aeroplanes fly above the weather.",
     ["List the four main layers in order", "Explain the temperature trend in each layer", "Explain why jet aircraft cruise in the lower stratosphere"]),
    ("m-f-02", "Case: Identify Weather Events in Your City", "meteorology-geoscience", "foundation", ["atmosphere-basics"],
     "Pick three weather events you experienced this month.",
     ["Describe each event", "Identify which layer of the atmosphere produced it", "Explain why that event cannot happen in the stratosphere"]),
    ("m-f-03", "Case: Lapse Rate Calculation", "meteorology-geoscience", "foundation", ["atmosphere-basics"],
     "A radiosonde reports 25 C at the surface and -5 C at 4 km.",
     ["Compute the environmental lapse rate", "Compare it with the standard average of 6.5 C/km", "Say whether the layer is warming or cooling with height"]),
    ("m-f-04", "Case: Read a Station Observation", "meteorology-geoscience", "foundation", ["weather-observation"],
     "A station reports: 1015 hPa, wind 270 at 10 kt, temperature 18 C, dew point 15 C.",
     ["Name the instrument behind each value", "State what the wind report means", "Estimate whether fog is likely tonight and why"]),
    ("m-f-05", "Case: Design a Rain-Gauge Experiment", "meteorology-geoscience", "foundation", ["weather-observation"],
     "Your school wants to measure rainfall for a week with simple equipment.",
     ["Design a homemade rain gauge", "Describe where to place it and why", "Explain how to convert collected depth to mm of rain"]),
    ("m-f-06", "Case: Compare Weather Instruments", "meteorology-geoscience", "foundation", ["weather-observation"],
     "You can buy a barometer, an anemometer, or a hygrometer — but only one.",
     ["Describe what each measures", "Choose one for a storm-warning station and justify", "Explain how the others could be improvised"]),
    ("m-f-07", "Case: Classify Your City's Climate", "meteorology-geoscience", "foundation", ["climate-zones"],
     "Find monthly temperature and precipitation averages for your hometown.",
     ["Identify the Koppen group and letter code", "Justify the classification with the data", "Predict which months are wettest and why"]),
    ("m-f-08", "Case: Compare Two Cities' Climates", "meteorology-geoscience", "foundation", ["climate-zones"],
     "Compare Singapore and Urumqi using monthly climate normals.",
     ["Classify each city in the Koppen system", "Explain the main driver of their difference", "Describe how each city's climate shapes daily life"]),
    ("m-f-09", "Case: Humidity and Dew Point in Practice", "meteorology-geoscience", "foundation", ["weather-observation"],
     "At noon: 28 C, dew point 16 C. At midnight: 16 C, dew point 15 C.",
     ["Compute the temperature-dew point spread at both times", "State when relative humidity is higher and why", "Predict whether fog forms overnight"]),
    # meteorology-geoscience — intermediate
    ("m-i-01", "Case: Radiation Balance Calculation", "meteorology-geoscience", "intermediate", ["atmospheric-physics"],
     "Given: solar constant 1361 W/m2, albedo 0.30.",
     ["Compute the absorbed solar radiation per square metre", "Explain why the surface is warmer than the effective temperature alone predicts", "Name the gases responsible"]),
    ("m-i-02", "Case: Greenhouse Effect Simulation", "meteorology-geoscience", "intermediate", ["atmospheric-physics"],
     "Model Earth with and without greenhouse gases.",
     ["Write the energy-balance equations for both cases", "Compute the no-greenhouse temperature", "Explain why the real surface temperature is about 15 C"]),
    ("m-i-03", "Case: Albedo from Satellite Data", "meteorology-geoscience", "intermediate", ["atmospheric-physics"],
     "Snow cover changes an area's albedo from 0.15 to 0.70.",
     ["Explain what albedo means", "Compute the change in reflected shortwave radiation", "Discuss the feedback this creates for snow melt"]),
    ("m-i-04", "Case: Front Passage Diary", "meteorology-geoscience", "intermediate", ["synoptic-patterns"],
     "A cold front passes your station: 30 C before, 18 C after.",
     ["Describe the wind shift you expect", "Describe the cloud and precipitation sequence", "Sketch the pressure trace before, during, and after passage"]),
    ("m-i-05", "Case: Track a Cyclone Lifecycle", "meteorology-geoscience", "intermediate", ["synoptic-patterns"],
     "You have four daily surface maps of a developing mid-latitude cyclone.",
     ["Identify the stage of each map", "Describe the front geometry in each stage", "Predict the weather at a city east of the system on day 3"]),
    ("m-i-06", "Case: Stability Diagnosis", "meteorology-geoscience", "intermediate", ["synoptic-patterns"],
     "An afternoon sounding shows a dry adiabatic lapse rate near the surface and moist conditions aloft.",
     ["Classify the stability of the lower layer", "Explain what happens to a rising unsaturated parcel", "State the weather you expect by evening"]),
    ("m-i-07", "Case: Verify a Numerical Forecast", "meteorology-geoscience", "intermediate", ["numerical-prediction-basics"],
     "A 48-hour model forecast predicted 12 mm of rain; your gauge recorded 4 mm.",
     ["List three possible causes of the miss", "Explain how model resolution could matter", "Describe how forecasters communicate this uncertainty"]),
    ("m-i-08", "Case: Explain Data Assimilation", "meteorology-geoscience", "intermediate", ["numerical-prediction-basics"],
     "Your classmate asks why forecasts cannot start directly from observations.",
     ["Explain the idea of the analysis step", "Describe why a background forecast is needed", "Give an everyday analogy for blending the two"]),
    ("m-i-09", "Case: Cloud Identification from Descriptions", "meteorology-geoscience", "intermediate", ["atmospheric-physics"],
     "Three reports: 'thin wispy streaks', 'layered grey with steady rain', 'towering with a flat top'.",
     ["Name each cloud genus", "State each cloud's height family", "Link each to its typical weather"]),
    # meteorology-geoscience — advanced
    ("m-a-01", "Case: Read an Ensemble Spaghetti Plot", "meteorology-geoscience", "advanced", ["ensemble-forecasting"],
     "A spaghetti plot of 500-hPa height shows tight clustering to day 4, then wide divergence.",
     ["Interpret the clustering", "Interpret the divergence after day 4", "Advise a farmer how to use this forecast"]),
    ("m-a-02", "Case: Spread-Skill Relationship", "meteorology-geoscience", "advanced", ["ensemble-forecasting"],
     "Compute spread-skill correlation for a 20-member ensemble over 30 days.",
     ["Define ensemble spread and forecast error", "Explain what a weak spread-skill correlation implies", "Propose two ways to improve the ensemble"]),
    ("m-a-03", "Case: Design a Small Ensemble", "meteorology-geoscience", "advanced", ["ensemble-forecasting"],
     "You have compute for 8 model runs instead of 1.",
     ["Choose an initial-perturbation strategy and justify it", "Describe what products you will generate", "Explain how you verify probabilistic forecasts"]),
    ("m-a-04", "Case: Interpret a Radar Loop", "meteorology-geoscience", "advanced", ["radar-satellite-analysis"],
     "A reflectivity loop shows a hook echo with 60+ dBZ and a velocity couplet.",
     ["Describe the storm structure", "Interpret the velocity couplet", "Write a one-line warning decision for the public"]),
    ("m-a-05", "Case: Dvorak Technique Practice", "meteorology-geoscience", "advanced", ["radar-satellite-analysis"],
     "Satellite IR imagery of a tropical cyclone shows a symmetric dense overcast with a small eye.",
     ["Describe the Dvorak pattern type", "Estimate the intensity stage", "List the technique's main limitations"]),
    ("m-a-06", "Case: Dual-Polarization Analysis", "meteorology-geoscience", "advanced", ["radar-satellite-analysis"],
     "Dual-pol data show low ZDR and low correlation coefficient in the hook region.",
     ["Explain what each variable measures", "Infer the particle type present", "Explain the operational significance for warnings"]),
    ("m-a-07", "Case: Downscaling Trade-Offs", "meteorology-geoscience", "advanced", ["numerical-prediction-basics"],
     "A city needs 1-km forecasts but the global model runs at 25 km.",
     ["Compare dynamical and statistical downscaling", "Recommend one for the city and justify", "List the error sources each approach inherits"]),
    ("m-a-08", "Case: ML Weather Model Critique", "meteorology-geoscience", "advanced", ["numerical-prediction-basics"],
     "Read a data-driven weather model paper (e.g. GraphCast or Pangu-Weather).",
     ["Summarize the architecture in three sentences", "Compare its strengths with traditional NWP", "Identify one failure mode unique to learned models"]),
    # information-engineering — foundation
    ("i-f-01", "Case: Write a Temperature Converter", "information-engineering", "foundation", ["python-basics"],
     "Write a Python function to convert Celsius to Fahrenheit and Kelvin.",
     ["Implement the two conversions", "Add input validation for implausible values", "Write a small test loop for edge cases"]),
    ("i-f-02", "Case: Build a Quiz Grader", "information-engineering", "foundation", ["python-basics"],
     "A teacher has 15 multiple-choice answers stored in two lists.",
     ["Compute the score as a percentage", "Print each wrong question number", "Handle a missing answer gracefully"]),
    ("i-f-03", "Case: Parse a CSV Log File", "information-engineering", "foundation", ["python-basics"],
     "A weather station CSV has date, temperature, humidity columns with some blanks.",
     ["Read the file with the csv module", "Skip or fill missing values and explain the choice", "Print the mean temperature per month"]),
    ("i-f-04", "Case: Choose the Right Data Structure", "information-engineering", "foundation", ["data-structures"],
     "You need: unique usernames, fast lookup by username, and ordered event history.",
     ["Pick a structure for each requirement", "Justify with complexity reasoning", "Write the three declarations in Python"]),
    ("i-f-05", "Case: Implement a Stack and a Queue", "information-engineering", "foundation", ["data-structures"],
     "Simulate a print-job queue and an undo stack.",
     ["Implement both with the right containers", "Show push/pop and enqueue/dequeue operations", "Explain the LIFO vs FIFO difference"]),
    ("i-f-06", "Case: Aggregate with Dictionaries", "information-engineering", "foundation", ["data-structures"],
     "A list of (city, temperature) pairs contains repeated cities.",
     ["Count readings per city with a dict", "Compute mean temperature per city", "Print results sorted by city name"]),
    ("i-f-07", "Case: Spot the Overfitting", "information-engineering", "foundation", ["intro-to-ai"],
     "Model A scores 99% on training and 61% on test; Model B scores 85% and 83%.",
     ["Identify which model overfits and why", "Explain what overfitting means in one sentence", "Recommend which model to deploy"]),
    ("i-f-08", "Case: Supervised vs Unsupervised in Daily Life", "information-engineering", "foundation", ["intro-to-ai"],
     "List three AI systems you used this week.",
     ["Classify each as supervised, unsupervised, or neither", "Identify the features and labels where supervised", "Explain one failure you observed"]),
    ("i-f-09", "Case: Plot a Temperature Series", "information-engineering", "foundation", ["python-basics"],
     "You have 30 days of temperatures in a list.",
     ["Plot the series with matplotlib", "Add axis labels and a title stating the finding", "Identify the warmest week from the chart"]),
    # information-engineering — intermediate
    ("i-i-01", "Case: k-NN from Scratch", "information-engineering", "intermediate", ["machine-learning-basics"],
     "Implement k-nearest neighbours without ML libraries.",
     ["Write euclidean_distance and knn_predict", "Test k=1,3,5 on a train/test split", "Report accuracy and explain the k effect"]),
    ("i-i-02", "Case: Design a Train-Test Split", "information-engineering", "intermediate", ["machine-learning-basics"],
     "A 200-row dataset has a rare class (8% positive).",
     ["Choose a split strategy (e.g. stratified) and justify it", "Explain why accuracy alone misleads here"]),
    ("i-i-03", "Case: Choose Evaluation Metrics", "information-engineering", "intermediate", ["machine-learning-basics"],
     "A fraud detector flags 90 transactions; 30 are real fraud; 20 frauds were missed.",
     ["Build the confusion matrix", "Compute precision, recall and F1", "Recommend a threshold change and justify"]),
    ("i-i-04", "Case: Perceptron by Hand", "information-engineering", "intermediate", ["neural-networks"],
     "Train a single perceptron on two labelled 2D points by hand.",
     ["Initialize weights and compute outputs", "Perform two update steps with a learning rate", "State when the perceptron stops learning and why"]),
    ("i-i-05", "Case: Train a Tiny MLP", "information-engineering", "intermediate", ["neural-networks"],
     "Use PyTorch (or numpy) for a 2-hidden-layer network on synthetic data.",
     ["Build the network and loss", "Train with Adam and plot the loss curve", "Explain the effect of the learning rate you chose"]),
    ("i-i-06", "Case: Backpropagation in One Paragraph", "information-engineering", "intermediate", ["neural-networks"],
     "Explain backpropagation to a peer who knows calculus but not ML.",
     ["Describe forward and backward passes", "Explain the role of the chain rule", "State what gradients are used for"]),
    ("i-i-07", "Case: Clean a Messy Dataset", "information-engineering", "intermediate", ["data-preprocessing"],
     "A CSV has duplicated rows, missing ages, and 'Male/male/M' in one column.",
     ["Deduplicate and report how many rows remain", "Choose and apply a missing-value strategy", "Normalize the categorical column"]),
    ("i-i-08", "Case: Encode Categorical Features", "information-engineering", "intermediate", ["data-preprocessing"],
     "A feature has 5 categories and another has 300.",
     ["Choose encodings for both and justify", "Explain the one-hot vs label trade-off", "Fit on training only and explain why"]),
    ("i-i-09", "Case: Leakage Audit", "information-engineering", "intermediate", ["data-preprocessing"],
     "A teammate scaled features before splitting, and included 'next-day price' as a feature.",
     ["Identify both leaks", "Explain how each inflates the evaluation", "Rewrite the pipeline correctly"]),
    # information-engineering — advanced
    ("i-a-01", "Case: Attention by Hand", "information-engineering", "advanced", ["transformers"],
     "Compute one head of scaled dot-product attention for 3 tokens.",
     ["Build Q, K, V matrices", "Compute attention weights and output", "Explain what the softmax temperature does"]),
    ("i-a-02", "Case: Tokenizer Experiment", "information-engineering", "advanced", ["transformers"],
     "Tokenize the same sentence with two different tokenizers.",
     ["Compare the resulting token sequences", "Explain why subword tokenization handles new words", "Show one failure of BPE-style tokenizers"]),
    ("i-a-03", "Case: BERT vs GPT Comparison", "information-engineering", "advanced", ["transformers"],
     "Run the same input through a masked LM and a causal LM.",
     ["Describe the architectural difference", "Predict how each handles the input", "Explain which suits classification vs generation"]),
    ("i-a-04", "Case: Mini RAG over Notes", "information-engineering", "advanced", ["rag-systems"],
     "Build a retrieval-augmented answerer over ten course-note files.",
     ["Implement chunking with overlap", "Build retrieval and a citation prompt", "Test an answerable, a cross-language, and an unanswerable question"]),
    ("i-a-05", "Case: Chunking Experiment", "information-engineering", "advanced", ["rag-systems"],
     "Compare chunk sizes 100/500/1000 words on ten questions.",
     ["Measure retrieval hit rate per size", "Explain the precision-recall trade-off observed", "Recommend a default and justify"]),
    ("i-a-06", "Case: Citation Audit", "information-engineering", "advanced", ["rag-systems"],
     "A RAG system answers 20 questions; you check each citation against its chunk.",
     ["Count supported, unsupported and missing citations", "Compute citation accuracy", "Propose one fix for the worst failure mode"]),
    ("i-a-07", "Case: Abstention Threshold Tuning", "information-engineering", "advanced", ["rag-systems"],
     "You have evidence scores for 30 answerable and 10 unanswerable questions.",
     ["Plot the two distributions", "Find the threshold minimizing combined error", "Discuss why some unanswerable questions still pass"]),
    ("i-a-08", "Case: Prompt Level Adaptation", "information-engineering", "advanced", ["transformers"],
     "Explain 'gradient descent' at foundation and advanced levels with one model.",
     ["Write both system prompts", "Generate both explanations", "Compare terminology and depth, and note one failure"]),
    ("i-a-09", "Case: Calibration Check", "information-engineering", "advanced", ["model-evaluation"],
     "A classifier reports 80% confidence on 100 predictions; 68 are correct.",
     ["Build a small reliability table", "Compute the expected calibration error", "Apply temperature scaling and re-evaluate"]),
    ("i-a-10", "Case: Error Analysis Report", "information-engineering", "advanced", ["model-evaluation"],
     "Your model confuses two classes disproportionately.",
     ["Build the per-class confusion matrix", "Inspect ten misclassified examples", "Classify errors as data, representation, or model limitations"]),
    ("i-a-11", "Case: Judge an LLM Evaluation", "information-engineering", "advanced", ["model-evaluation"],
     "An evaluation claims '95% accuracy' on a benchmark with no details.",
     ["List the missing reproducibility details", "Explain why test-set contamination matters", "Write the checklist for a credible evaluation"]),
]

RUBRIC_TEMPLATE = (
    "- Correct core reasoning (40%)\n"
    "- Correct technical details and calculations (30%)\n"
    "- Clear, structured writing (20%)\n"
    "- Honest discussion of limitations (10%)"
)


def case_markdown(case) -> str:
    case_id, title, _disc, _level, _kps, scenario, tasks = case
    task_lines = "\n".join(f"{i}. {task}" for i, task in enumerate(tasks, 1))
    return (
        f"# {title}\n\n"
        f"## Scenario\n\n{scenario}\n\n"
        f"## Your Tasks\n\n{task_lines}\n\n"
        f"## Deliverable\n\nA short report (300-500 words) with the reasoning for each task.\n\n"
        f"## Rubric\n\n{RUBRIC_TEMPLATE}\n"
    )


def main() -> None:
    CASES_DIR.mkdir(parents=True, exist_ok=True)
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    existing_files = {e.get("file") for e in manifest}
    added = 0
    for case in CASES:
        case_id, title, discipline, level, kps, _scenario, _tasks = case
        filename = f"cases/{case_id}.md"
        if filename in existing_files:
            continue
        (CASES_DIR / f"{case_id}.md").write_text(case_markdown(case), encoding="utf-8")
        manifest.append({
            "file": filename,
            "title": title,
            "discipline": discipline,
            "level": level,
            "knowledge_points": kps,
            "resource_type": "case",
            "source": "Generated case task (v0.1 — for teacher review)",
            "case": True,
        })
        existing_files.add(filename)
        added += 1
    MANIFEST_PATH.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Added {added} case tasks; manifest now has {len(manifest)} entries.")


if __name__ == "__main__":
    main()
