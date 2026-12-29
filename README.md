# 💰 Intelligent Expense Analytics & Spending Forecasting

A Python-based personal finance analytics application that helps users track expenses, analyze spending patterns, manage budgets, forecast monthly expenditure and identify unusual transactions.

Built using Python, Streamlit, SQLite and Machine Learning.

## 🚀 Live Demo

[![Streamlit App](https://img.shields.io/badge/Streamlit-Live%20Demo-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)](https://expense-tracker1-zyc64gezbsguaxwzfnuxci.streamlit.app/)

**[Launch Live Dashboard](https://expense-tracker1-zyc64gezbsguaxwzfnuxci.streamlit.app/)**

## 🛠️ Technology Stack

![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Pandas](https://img.shields.io/badge/Pandas-150458?style=for-the-badge&logo=pandas&logoColor=white)
![NumPy](https://img.shields.io/badge/NumPy-013243?style=for-the-badge&logo=numpy&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003B57?style=for-the-badge&logo=sqlite&logoColor=white)
![Plotly](https://img.shields.io/badge/Plotly-3F4F75?style=for-the-badge&logo=plotly&logoColor=white)
![Scikit-learn](https://img.shields.io/badge/Scikit--Learn-F7931E?style=for-the-badge&logo=scikitlearn&logoColor=white)

## 📌 Project Overview

This project combines expense management, exploratory data analysis,
interactive visualization and machine learning in a single application.

It transforms expense records into meaningful insights, allowing
users to understand their spending habits, monitor budgets and
explore future spending estimates.

## ✨ Key Features

### Expense Management

- Add, view, update and delete expenses.
- Search and filter expense records.
- Automatic data storage using SQLite.
- Custom expense categories.
- CSV data import.
- CSV and Excel report export.
- Migration of existing JSON expense records.

### Budget Management

- Overall monthly spending budgets.
- Category-wise monthly budgets.
- Budget utilization tracking.
- Spending comparison against budget limits.

### Data Analytics and Visualization

- Data cleaning and preprocessing.
- Exploratory Data Analysis (EDA).
- Interactive Plotly visualizations.
- Seven-page Streamlit dashboard.
- Spending pattern analysis.
- Automated financial insights.

### Machine Learning

- Monthly spending forecasting.
- Baseline forecasting methods.
- Linear Regression.
- Random Forest Regression.
- Unusual expense detection.

## 📊 Dashboard

The application provides seven interactive dashboard pages
covering expense management, spending analytics, budgets,
forecasting, anomaly detection and financial reporting.

## 🧠 Machine Learning Workflow

```text
Historical Expense Data
          |
          v
Data Cleaning and Preprocessing
          |
          v
Exploratory Data Analysis
          |
          v
Monthly Spending Aggregation
          |
          v
Forecasting Models
          |
          v
Model Evaluation
          |
          v
Spending Forecast
```

The project compares baseline forecasting methods with
Linear Regression and Random Forest Regression.

Anomaly detection is used to identify unusual transactions
that may require further review.

## 📁 Dataset

The application includes approximately 1,000 synthetic
expense transactions covering 2024 to 2026.

Enable **Use synthetic demo data** in the sidebar to explore
the application without manually entering expenses.

The demonstration dataset is computer-generated, uses a
separate database and does not represent real financial data.

## ⚙️ Installation and Setup

### Prerequisites

- Python 3.11 or newer
- Git

### 1. Clone the repository

```bash
git clone https://github.com/Amit-Jagate/Expense-tracker1.git
```

### 2. Navigate to the project directory

```bash
cd Expense-tracker1
```

### 3. Create a virtual environment

```powershell
python -m venv .venv
```

### 4. Activate the virtual environment

```powershell
.venv\Scripts\activate
```

### 5. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 6. Run the application

```bash
python -m streamlit run app.py
```

Alternatively, Windows users can double-click
`run_dashboard.bat` to launch the application.

## 💻 Additional Commands

| Command | Purpose |
|---------|---------|
| `python main.py` | Command-line expense tracker |
| `python analytics.py` | Expense data analysis |
| `python charts.py` | Expense visualizations |
| `python -m pytest` | Run automated tests |

## 📂 Project Structure

```text
Intelligent_Expense_Analytics/
|
|-- app.py
|-- main.py
|-- analytics.py
|-- charts.py
|-- requirements.txt
|-- run_dashboard.bat
|-- README.md
|
|-- expense_tracker/
|   |-- utils.py
|   |-- database.py
|   |-- manager.py
|   |-- preprocessing.py
|   |-- eda.py
|   |-- visualization.py
|   |-- forecasting.py
|   |-- anomaly.py
|   |-- insights.py
|
|-- scripts/
|-- data/
|-- models/
|-- tests/
|-- docs/
```

## 🔄 Legacy Data Migration

Existing expense records stored in `data/expense.json`
are migrated into `data/expenses.db` on the first run.

The original JSON file remains unchanged.

## 📸 Screenshots

Dashboard screenshots will be added to `docs/screenshots/`.

Explore the live application using the deployment link above.

## 🎯 Skills Demonstrated

- Python Programming
- Object-Oriented Programming
- SQL and Database Management
- Data Cleaning and Preprocessing
- Exploratory Data Analysis
- Statistical Analysis
- Interactive Data Visualization
- Machine Learning
- Predictive Modelling
- Anomaly Detection
- Application Testing
- Cloud Deployment
- Git and GitHub

## ⚠️ Project Limitations

- Currently supports a single user and one currency (INR).
- User authentication is not implemented.
- Forecasting uses limited monthly observations and
  currently produces large prediction errors.
- Months without expense records are treated as zero spending.
- Anomaly detection provides statistical indications,
  not confirmed fraud detection.
- Repeating migration after editing a migrated record
  may restore the original JSON record.
- Local SQLite storage may not persist across cloud restarts.

## 🔮 Future Enhancements

- Recurring expense management.
- Individual budgets for different months.
- Improved forecasting using additional historical data.
- User authentication and multi-user support.
- Bank statement parsing.
- Cloud database integration.

## 📚 Documentation

- [Machine Learning Methodology](docs/METHODOLOGY.md)
- [Project Changes](docs/CHANGES.md)
- [Technical Interview Questions](docs/INTERVIEW_QA.md)

## 🌐 Deployment

Hosted on Streamlit Community Cloud.

[Access Live Application](https://expense-tracker1-zyc64gezbsguaxwzfnuxci.streamlit.app/)

## 👨‍💻 Author

**Amit Jagate**

Computer Science and Data Science Student  
Bangalore Institute of Technology

[![GitHub](https://img.shields.io/badge/GitHub-Amit--Jagate-181717?style=for-the-badge&logo=github)](https://github.com/Amit-Jagate)

---

⭐ If you find this project useful, consider starring the repository.
