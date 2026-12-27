Zippto Night Owl 🌙
An end-to-end data analytics project exploring whether Zippto should continue its 12 AM–4 AM night-delivery service.

Zippto Night Owl analyses order-level data, evaluates the unit economics of night delivery, measures the impact of free night delivery through an experiment, and presents the findings in an interactive Streamlit dashboard and a CFO-style report.
Main recommendation from the analysis: Do not continue night delivery in its current form. End free night delivery, charge a ₹25 fee, stop night service in Gurugram and Hyderabad, and retain Bengaluru and Mumbai for an eight-week test with a refund-adjusted margin condition. See the report for assumptions and limitations.

Project overview
The analysis covers orders from 3 August to 22 November 2026. Night delivery is defined as 00:00–04:00 IST.

The project investigates four main questions:
1. Are night orders profitable after accounting for delivery and store operating costs?
2. Does free night delivery increase customer ordering behaviour?
3. Does the effect of free delivery persist, or does it fade over time?
4. Which cities could potentially support night delivery at a ₹25 delivery fee?
Key findings
- The cleaned dataset contains 316,981 delivered orders.
- Night orders have an estimated contribution margin of −₹21.52 per order, compared with +₹97.17 for day orders, before refund deductions.
- Free night delivery increased night orders per assigned user by approximately 14.9% compared with the control group.
- The weekly lift declined from approximately 37% in week 1 to 0% in week 8.
- At a ₹25 night fee, the estimated break-even requirement is about 37 orders per store-night.
- The report's ₹25-fee scenario estimates approximately 43 orders per store-night in Bengaluru, 37 in Mumbai, and 21 each in Gurugram and Hyderabad. These are projections based on control-group behaviour, not a direct test of the proposed city closures.
Important: The figures above follow the definitions and assumptions in the accompanying analysis report. The report also discusses the effect of subtracting refunds, which makes the economics less favourable.
Features
1. Data cleaning and preparation
- Removes duplicate orders.
- Handles test and cancelled orders.
- Converts UTC timestamps to IST where required.
- Standardises city names using store mappings.
- Reconciles refund rows with their original orders.
- Creates a cleaned order-level dataset for analysis.
2. SQL analysis
- Answers 12 business questions using SQL.
- Analyses order volume, GMV, average order value, on-time delivery, refunds and contribution margin.
- Compares night and day performance by city and hour.
- Estimates store-level break-even order volumes.
3. Experiment analysis
- Compares the free-delivery group with the control group.
- Checks group balance and pre-experiment behaviour.
- Calculates differences, confidence intervals and p-values.
- Tracks weekly treatment lift to examine whether the effect fades.
- Includes additional regression-adjusted and scenario analyses.
4. Interactive Streamlit dashboard
The dashboard has two main sections:
- Dashboard: Trend, unit economics, experiment and drill-down views, with filters for exploring the cleaned order data.
- Playground: An interactive scenario simulator. Users can change the night delivery fee, assumed price sensitivity, rider cost, open cities and refund treatment to see the estimated effect on city-level and total weekly profit.
The Playground is a scenario model. It should not be interpreted as proof that untested fee levels or operating changes will produce the predicted results.
Technology stack
- Python — analysis and application logic
- SQL — data cleaning and business analysis
- DuckDB — analytical SQL engine
- Pandas, NumPy — data manipulation and calculations
- SciPy, Statsmodels — statistical testing and regression
- Streamlit — interactive dashboard
- Plotly — interactive charts
- Parquet / PyArrow — analytical data storage
Project structure
The scripts supplied with this project use the following supporting folders and files. Keep the data and SQL files in the expected locations.
zippto-night-owl/
│
├── app.py
├── analysis.py
├── check.py
├── economics.py
├── experiment.py
├── prepare.py
├── questions.py
├── run.py
├── requirements.txt
├── README.md
├── .gitignore
│
├── sql/
│   ├── clean.sql
│   └── questions.sql
│
├── data/
│   ├── orders.csv
│   ├── customers.csv
│   ├── stores.csv
│   ├── experiment_assignment.csv
│   └── ... generated files
│
└── zippto_report.pdf
The raw data filenames above are illustrative: use the exact filenames referenced inside your sql/clean.sql file. The Python scripts expect the SQL and data folders to exist. The dashboard also expects data/dash.parquet, data/stores.csv, data/experiment_assignment.csv and data/customers.csv.
Setup and installation
1. Clone the repository
git clone <your-repository-url>
cd zippto-night-owl
2. Create and activate a virtual environment
Windows:
python -m venv .venv
.venv\Scripts\activate
macOS / Linux:
python3 -m venv .venv
source .venv/bin/activate
3. Install dependencies
pip install -r requirements.txt
4. Add the required data and SQL files
Place the source datasets in data/ and the SQL scripts in sql/. In particular, sql/clean.sql is required by the analysis scripts; sql/questions.sql is required by questions.py and run.py.

Do not upload private, confidential or licensed raw data to a public repository. If the dataset cannot be shared, provide a small synthetic sample or instructions for obtaining authorised access.
Run the project
Run commands from the project root directory.
Validate the cleaned data
python check.py
This checks the raw row count, deduplicated row count and delivered-order count.
Run the business questions
python questions.py
Analyse unit economics
python economics.py
Analyse the experiment
python experiment.py
Run the extended analysis
python analysis.py
This script performs additional checks and writes analysis outputs such as experiment results, weekly results, forecasts and scenario results into data/.
Prepare dashboard data
python prepare.py
This creates data/dash.parquet, which is read by the Streamlit application.

Alternatively, run.py runs the SQL question blocks and creates dashboard data and saved answers:
python run.py
Launch the dashboard
streamlit run app.py
Streamlit will print a local URL in the terminal. Open that URL in your browser.
Business methodology
Contribution margin
The report calculates contribution margin using the following cost components:
Contribution margin per order
= Net revenue
  − Rider cost
  − Packaging cost
  − Allocated night store cost
The report describes net revenue as 22% of (GMV − discount), plus the delivery fee. Night store cost is allocated from the fixed operating cost of night-enabled stores across the relevant night orders.

Refund treatment is shown separately in the report and scenario analysis. Check the metric definition before comparing figures across sections.
Experiment approach
Customers were assigned to a free-night-delivery group or a control group. The analysis compares night orders per assigned user and examines weekly changes in the difference between groups. It also checks pre-experiment balance and reports uncertainty measures.
Break-even approach
The estimated break-even order volume is calculated by dividing the fixed store cost per night by the contribution available per order before that fixed store cost:
Break-even orders per store-night
= Fixed store cost per night
  ÷ Contribution per order before store cost
City-level ₹25-fee estimates scale control-group behaviour to the wider customer base. They are projections and depend on the assumptions described in the report.
Report
The accompanying zippto_report.pdf contains:
- Executive recommendation
- Data-quality checks and cleaning decisions
- Night-versus-day unit economics
- City-level break-even analysis
- Answers to 12 business questions
- Free-delivery experiment results
- Weekly novelty-effect analysis
- Forecast and bonus analyses
- AI-use disclosure, validation checks and limitations
- SQL appendix
Limitations
- The analysis covers an eight-week post-launch period; it cannot establish long-term customer behaviour.
- The weekly decline in treatment lift suggests the initial effect may not persist.
- The ₹25-fee city estimates are projections based on control-group behaviour, not a separate experiment for every proposed operating scenario.
- The report notes that the data does not include a group without night delivery, so the effect of closing night service on daytime orders cannot be established.
- Refund treatment materially changes the estimated margin. The report presents both the cost-sheet view and refund-adjusted view.
- Forecasts use recent weekday averages and do not fully account for holidays, price changes or store closures.
Author
Amisha Srivastava
Data analytics project — Zippto Night Owl
