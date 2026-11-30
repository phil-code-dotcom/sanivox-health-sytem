# SANIVOX
### AI-assisted workplace decision support for health-system teams

**Turning complex health-system data into clearer operational insights and better-informed decisions.**

<p align="center">
  <a href="https://sanivox-health-sytem.vercel.app/">
    <strong>Explore the Live Platform →</strong>
  </a>
  &nbsp; | &nbsp;
  <a href="https://github.com/phil-code-dotcom/sanivox-health-sytem">
    <strong>View Source Code</strong>
  </a>
</p>

---

## Overview

SANIVOX is an AI-assisted workplace decision-support platform for healthcare administrators, health-system analysts, planners and policymakers. It brings together tools to explore health-system resilience, recovery and performance, compare indicators, investigate potential pressure points and frame questions for further analysis.

The built-in dashboard uses a **synthetic dataset covering 32 countries**. Users can also upload aggregate quarterly health-system data for a separate, descriptive CSV analysis. The AI assistant answers questions about the platform, its methods and the built-in synthetic dataset; uploaded CSVs are not shared with it.

SANIVOX supports exploration and discussion. Its illustrative data and analyses are not verified evidence about real health systems and should not be treated as operational recommendations.

---

## The Problem

Health-system teams often need to review service, capacity, workforce and resource indicators together. When measures sit in separate reports or spreadsheets, comparing patterns over time and deciding which questions need closer analysis can be difficult.

SANIVOX brings supported indicators, comparisons, descriptive trends and correlations into one workspace. It helps users examine patterns and potential pressure points, while keeping the limits visible: the built-in country data is synthetic, and observed correlations do not establish causes.

---

## Our Solution

SANIVOX provides a focused set of tools for common analytical tasks:

- Filter and review synthetic country-level strain, recovery and efficiency indicators.
- Open country profiles and examine indicators across periods.
- Compare available scores, measures and trends across up to five countries.
- Review precomputed findings and explore cross-country correlations.
- Upload aggregate quarterly CSV data, inspect descriptive trends and export a summary.
- Ask the AI assistant questions about Sanivox's methods and built-in synthetic data.

These features can help teams structure exploration and identify topics for further review. They do not monitor live services, forecast outcomes, or prescribe operational actions.

---

## Vision

Make health-system indicators easier to explore, compare and discuss.

## Mission

Provide practical tools for exploring health-system resilience, recovery and performance data.

## Core Philosophy

**Explore the indicators. Compare patterns. Investigate questions.**

---

# Platform Capabilities

The current application contains the following analysis and exploration tools.

## 1. Dashboard

Filter and sort the 32-country synthetic dataset, review summary scores, and switch between country cards, a table and a strain/recovery quadrant chart. These views support exploration; they do not represent verified national performance.

## 2. Country-Level Analysis

Open a country profile to examine the synthetic strain, recovery and efficiency scores, phase measures, workforce indicators and available time series.

## 3. Comparative Analysis

Select up to five countries and compare available scores, indicators, phases, time series and correlation summaries. Comparisons are based on the synthetic built-in dataset.

## 4. Insights and Analytics

Review precomputed findings from the synthetic dataset, with supporting charts, tables and methodology. Treat them as illustrative patterns for exploration, not real-world evidence.

## 5. Performance Drivers

Explore cross-country correlations among selected synthetic health-system inputs and outcomes. Correlation describes association in this dataset; it does not show that one measure causes another.

## 6. AI-Assisted Data Exploration

The assistant answers questions about Sanivox's interface, methods and built-in synthetic dataset. It uses the active country or comparison context when available and is limited to information provided by the platform.

It does **not** analyze uploaded CSV files, monitor live health services, provide diagnoses or personal medical advice, recommend operational actions, or provide validated forecasts. Responses are AI-generated and should be checked against the displayed data and methods.

## 7. CSV Analysis

Upload aggregate quarterly health-system data using the Sanivox CSV template. The tool validates and previews the file, calculates descriptive averages and first-to-last changes for selected measures, and lets users export a summary. Uploaded files are processed for the analysis, not saved, and not shared with the AI assistant. This tool does not produce causal findings or the built-in country scores.

---

# Who SANIVOX Serves

SANIVOX is intended for workplace exploration by people who review health-system performance and plan further analysis.

| User | Example workplace task |
|---|---|
| Healthcare administrators | Review available service and capacity indicators; use aggregate quarterly CSV summaries to prepare questions for operational review. |
| Health-system analysts | Filter country measures, compare periods, inspect precomputed findings and examine correlations. |
| Planners | Explore patterns in strain and recovery, then identify areas that need local evidence or further analysis. |
| Policymakers | Compare illustrative country-level patterns and use them to frame questions—not to rank real health systems or set policy directly. |

---

# Understanding the Data

Data integrity and transparency are fundamental to SANIVOX.

### Current dataset

The current platform explores health-system resilience, recovery and performance across **32 countries**.

The current implementation uses synthetic data.

Synthetic data is artificially generated for analytical demonstration and exploration. It does not represent verified real-world measurements or actual patient records.

### Why synthetic data?

Synthetic data enables the development and demonstration of analytical workflows without implying access to confidential patient information or making unsupported claims about national healthcare performance.

It provides a controlled environment for:

- Demonstrating interactive visualisations.
- Testing analytical functionality.
- Exploring relationships between indicators.
- Demonstrating comparative analysis.
- Developing and validating application workflows.

### Data transparency

SANIVOX distinguishes between analytical demonstrations and empirical findings.

Users should not interpret synthetic country scores, rankings or trends as official national health statistics.

Where environmental, waste or other resource-efficiency indicators are represented as proxies, they should be understood as analytical approximations rather than direct measurements.

Future integration of validated datasets will require appropriate source documentation, data-quality assessment, methodological review and contextual interpretation.

---

# Technology Stack

SANIVOX uses a modern frontend and Python-based backend architecture.

### Frontend

| Technology | Purpose |
|---|---|
| React 19 | Component-based user interface. |
| JavaScript | Application logic and interactions. |
| Vite | Development server and build tooling. |
| Tailwind CSS 4 | Responsive interface styling. |
| Recharts | Interactive data visualisation. |

### Backend

| Technology | Purpose |
|---|---|
| Python | Backend application development. |
| FastAPI | REST API framework. |
| Pandas | Data processing and manipulation. |
| NumPy | Numerical computation and analytical operations. |

### Deployment

| Platform | Purpose |
|---|---|
| Vercel | Live frontend deployment. |
| GitHub | Source-code hosting and version control. |

---

# System Architecture

SANIVOX separates its presentation, backend processing and analytical responsibilities.

```mermaid
flowchart TD
    A[User] --> B[React Frontend]
    B --> C[Interactive Dashboard]
    C --> D[Country Analysis]
    C --> E[Comparative Analysis]
    C --> F[Insights and Drivers]
    C --> G[AI Assistant]

    B --> H[FastAPI Backend]
    H --> I[Data Processing]
    I --> J[Pandas and NumPy]
    J --> K[Analytical Dataset]
    K --> H
    H --> B
```

### Architectural components

**Presentation layer:** React provides the interactive interface and user experience.

**API layer:** FastAPI provides the backend communication interface.

**Data processing layer:** Python, Pandas and NumPy support data manipulation and numerical operations.

**Visualisation layer:** Recharts transforms relevant data into interactive visual representations.

**Analytical interaction layer:** The platform provides interfaces for exploring indicators, relationships and insights.

This modular approach provides a foundation for future data integration and additional analytical capabilities.

---

# Getting Started

Developers interested in exploring or contributing to SANIVOX can run the project locally.

## Prerequisites

Ensure that you have installed:

- Git.
- Node.js.
- PNPM.
- Python 3.10 or a compatible version supported by the backend dependencies.
- pip.

## 1. Clone the repository

```bash
git clone https://github.com/phil-code-dotcom/sanivox-health-sytem.git
```

## 2. Navigate into the project

```bash
cd sanivox-health-sytem
```

## 3. Set up the frontend

```bash
cd frontend
```

Install dependencies:

```bash
pnpm install
```

Start the development server:

```bash
pnpm dev
```

The Vite development server will display the local application URL.

## 4. Set up the backend

Open another terminal:

```bash
cd sanivox-health-sytem/backend
```

Create a virtual environment:

```bash
python -m venv venv
```

Activate it on Linux or macOS:

```bash
source venv/bin/activate
```

Install the backend dependencies using the dependency file provided in the backend directory.

For a `requirements.txt` installation:

```bash
pip install -r requirements.txt
```

Start the FastAPI application using the actual application entry point configured in the backend.

For example, if the entry point is `main.py` and the application instance is named `app`:

```bash
uvicorn main:app --reload
```

FastAPI documentation is typically accessible at:

```text
http://localhost:8000/docs
```

Check the backend configuration for the actual port, entry point and API routes.

---

# Project Structure

The repository is organised into three principal areas:

```text
sanivox-health-sytem/
│
├── backend/
│   └── Python API and data-processing services
│
├── data/
│   └── Analytical datasets and related data resources
│
├── frontend/
│   └── React application and user interface
│
└── .gitignore
```

The frontend, backend and data resources are separated to support clearer development responsibilities and maintainability.

---

# Deployment

SANIVOX is publicly accessible through its deployed web application.

**Live application:**

https://sanivox-health-sytem.vercel.app/

**Source repository:**

https://github.com/phil-code-dotcom/sanivox-health-sytem

The frontend is deployed on Vercel.

The backend deployment and API availability should be configured and documented according to the active backend hosting environment.

For future production deployments, ensure that:

- Environment variables are configured securely.
- API endpoints point to the correct backend environment.
- Cross-origin requests are appropriately configured.
- Production dependencies are managed correctly.
- Errors and application logs are monitored.
- Data sources and analytical calculations are documented.

---

# Development Roadmap

SANIVOX is envisioned as an extensible health-system intelligence platform.

The following opportunities outline potential areas for further development.

### 1. Evidence-Based Data Integration

Integrate validated health-system datasets from recognised sources, subject to appropriate licensing, quality assessment and methodological review.

Potential sources include:

- World Health Organization (WHO).
- World Bank Open Data.
- OECD health statistics.
- Relevant national health information systems.
- Other reputable public-health research repositories.

### 2. Advanced Predictive Analytics

Explore statistical and machine-learning approaches for:

- Recovery pattern analysis.
- Performance forecasting.
- Risk identification.
- Resource pressure modelling.
- Early identification of potential system vulnerabilities.

### 3. Expanded Comparative Intelligence

Extend comparative analysis to additional countries, indicators and health-system dimensions.

### 4. Improved AI-Assisted Exploration

Develop more context-aware analytical assistance capable of explaining indicators, exploring relationships and supporting evidence-based interpretation.

### 5. Research and Policy Support

Develop features that help researchers and policymakers explore scenarios, compare outcomes and investigate possible areas for health-system improvement.

### 6. Real-World Validation

Work with public-health researchers and relevant institutions to validate analytical frameworks, evaluate data quality and improve the reliability of performance indicators.

These are development opportunities, not claims of existing validated functionality.

---

# Research and Methodological Considerations

SANIVOX is particularly relevant to interdisciplinary research involving:

- Health-system resilience.
- Public-health analytics.
- Healthcare capacity.
- Health-system recovery.
- Healthcare performance measurement.
- Comparative health-system research.
- Data science and public policy.

As the platform evolves, methodological transparency will remain essential.

Any future empirical analysis should document:

1. Data sources.
2. Data collection periods.
3. Indicator definitions.
4. Data preprocessing procedures.
5. Missing-data treatment.
6. Scoring and normalisation methods.
7. Statistical assumptions.
8. Analytical limitations.
9. Validation procedures.

The distinction between correlation, association and causation must be maintained throughout analytical reporting.

---

# Contributing

SANIVOX welcomes collaboration from individuals and organisations interested in improving health-system intelligence.

We recognise that meaningful healthcare innovation requires contributions from multiple disciplines.

We welcome developers, researchers, data scientists, healthcare professionals, public-health specialists and designers.

### Areas for contribution

- Frontend engineering.
- Backend engineering.
- Data engineering.
- Data science.
- Statistical modelling.
- Healthcare informatics.
- Public-health research.
- AI and machine learning.
- UI/UX design.
- Documentation and testing.

### Contribution workflow

1. Fork the repository.
2. Create a feature branch.
3. Make your changes.
4. Test your implementation.
5. Commit your changes.
6. Submit a pull request with a clear explanation.

Example:

```bash
git checkout -b feature/new-analytics-module
```

```bash
git add .
git commit -m "feat: add new analytics module"
git push origin feature/new-analytics-module
```

Please ensure that contributions are documented, maintainable and consistent with the project's existing architecture.

---

# Responsible Use and Data Ethics

SANIVOX recognises that healthcare-related information requires responsible handling.

The platform's development should follow principles of:

- Data transparency.
- Privacy-conscious design.
- Responsible AI use.
- Analytical accountability.
- Reproducibility.
- Appropriate data governance.
- Clear communication of limitations.

Synthetic data should not be misrepresented as actual health-system measurements.

AI-generated insights should not replace expert evaluation or independent research validation.

SANIVOX is an analytical and exploratory platform, not a clinical diagnostic system or a substitute for professional medical judgement.

---

# Frequently Asked Questions

### What is SANIVOX?

SANIVOX is an AI-assisted workplace decision-support platform for exploring health-system resilience, recovery and performance. Its built-in country dataset is synthetic; it also offers separate descriptive analysis of uploaded aggregate quarterly CSV data.

### How many countries does SANIVOX currently cover?

The current demonstration dataset covers 32 countries.

### Does SANIVOX use real national healthcare statistics?

The current implementation uses synthetic data. Its illustrative outputs should not be interpreted as verified national statistics.

### Who can use SANIVOX?

The platform is relevant to healthcare policymakers, researchers, public-health professionals, healthcare administrators, development organisations, students and data analysts.

### Is SANIVOX a hospital management or patient booking system?

No. SANIVOX does not manage hospital operations or patient appointments. It provides tools to explore indicators and describe patterns for further analysis.

### Can developers contribute?

Yes. Developers and multidisciplinary collaborators can explore the public repository and contribute improvements.

### Does SANIVOX provide medical diagnoses?

No. The AI assistant does not diagnose, provide personal medical advice, make operational recommendations, or produce validated forecasts. It answers questions about the platform, methods and built-in synthetic dataset, and does not receive uploaded CSV files.

---

# Why SANIVOX Matters

Understanding resilience and recovery requires context, suitable data and careful interpretation. SANIVOX makes a set of indicators and exploratory tools easier to navigate, while making clear that its synthetic results are not evidence about real health systems.

The platform's purpose is to help teams compare available measures, investigate questions and identify where further local analysis may be useful.

---

# Explore Health-System Performance

SANIVOX is an evolving decision-support prototype. Its current built-in analyses use synthetic data; validating measures and integrating suitable real-world data would require future research and review.

We welcome collaboration from:

- Health-system analysts and planners.
- Public-health researchers and universities.
- Healthcare administrators and policymakers.
- Software, data and design contributors.

**Explore SANIVOX**

🌐 Live Platform: https://sanivox-health-sytem.vercel.app/

💻 GitHub Repository: https://github.com/phil-code-dotcom/sanivox-health-sytem

---

<p align="center">
  <strong>SANIVOX</strong>
  <br/>
  AI-assisted exploration of synthetic health-system data.
  <br/><br/>
  <em>Turning complex indicators into clearer questions for further analysis.</em>
</p>
