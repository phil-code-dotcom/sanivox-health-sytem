# SANIVOX — Frontend

### Health System Resilience, Recovery & Performance Intelligence

The SANIVOX frontend is a modern, interactive web application designed to make health-system resilience and performance analytics accessible through intuitive data visualisation, comparative analysis and intelligent exploration.

Built with **React 19 and Vite**, the application provides a responsive interface for exploring country-level health-system indicators, understanding performance patterns and interacting with analytical insights.

**Live Application:** https://sanivox-health-sytem.vercel.app/

**Source Repository:** https://github.com/phil-code-dotcom/sanivox-health-sytem

---

## 1. Overview

The SANIVOX frontend serves as the presentation and interaction layer of the SANIVOX platform.

It connects users to analytical capabilities through an accessible and responsive interface, transforming complex health-system information into interactive visual experiences.

The frontend communicates with the Python FastAPI backend through REST API endpoints.

### Core Application Modules

- **Dashboard:** Overview of health-system resilience and performance indicators.
- **Country Analysis:** Explore individual country profiles and performance metrics.
- **Comparative Analysis:** Compare indicators and performance across countries.
- **Insights:** Explore analytical findings, patterns and trends.
- **Performance Drivers:** Investigate factors associated with health-system performance.
- **AI Assistant:** Interact with the platform's analytical information through an AI-assisted interface.

The current platform demonstrates these capabilities using synthetic data covering 32 countries. Its outputs should not be interpreted as verified national health statistics.

---

## 2. Technology Stack

| Technology | Purpose |
|---|---|
| React 19 | Component-based frontend development |
| Vite | Development server and build tooling |
| JavaScript | Application logic |
| Tailwind CSS 4 | Styling and responsive design |
| Recharts | Data visualisation |
| PNPM | Package management |
| Oxlint | Code linting |
| REST API | Backend communication |

---

## 3. Getting Started

Follow these instructions to set up the frontend locally.

### Prerequisites

Ensure you have the following installed:

- Node.js
- PNPM
- Git

### Clone the Repository

```bash
git clone https://github.com/phil-code-dotcom/sanivox-health-sytem.git
```

### Navigate to the Frontend Directory

```bash
cd sanivox-health-sytem/frontend
```

### Install Dependencies

```bash
pnpm install
```

### Start the Development Server

```bash
pnpm dev
```

Vite will start the development server and provide a local URL, typically:

```text
http://localhost:5173
```

Open the URL in your browser to access the application.

---

## 4. API Configuration

The SANIVOX frontend communicates with the backend through REST API endpoints.

By default, the application uses the same-origin `/api` path. This configuration is suitable when the backend serves the frontend application from the same origin or when a suitable reverse proxy forwards API requests.

### Connecting to a Separately Hosted Backend

When the frontend and backend are hosted separately, configure the backend origin using the `VITE_API_BASE_URL` environment variable.

Create a `.env` file in the frontend root directory:

```env
VITE_API_BASE_URL=http://localhost:8000
```

The frontend automatically appends `/api` to the configured backend origin.

For example:

```text
Configured origin:
http://localhost:8000

Resulting API base:
http://localhost:8000/api
```

### Production Configuration

For a live deployment, configure `VITE_API_BASE_URL` in the frontend hosting provider's environment variables.

For Vercel:

1. Open the SANIVOX project in the Vercel dashboard.
2. Navigate to Settings.
3. Select Environment Variables.
4. Add `VITE_API_BASE_URL`.
5. Set its value to the deployed backend origin.
6. Select the appropriate deployment environments.
7. Redeploy the application.

**Important:** Vite exposes variables prefixed with `VITE_` to frontend code. Never store private API keys, passwords, database credentials or other server secrets in these variables.

If the backend is hosted separately, ensure that its CORS configuration permits requests from the deployed frontend origin.

---

## 5. Available Development Scripts

The following commands are available through PNPM:

| Command | Description |
|---|---|
| `pnpm dev` | Starts the Vite development server. |
| `pnpm build` | Creates an optimised production build. |
| `pnpm preview` | Locally previews the production build. |

Additional linting or testing scripts should be checked in `package.json`.

---

## 6. Production Build

To generate the production-ready frontend:

```bash
pnpm build
```

Vite compiles and bundles the application into the `dist/` directory.

To preview the generated build locally:

```bash
pnpm preview
```

The generated `dist/` directory is the frontend deployment artifact.

---

## 7. Project Structure

The frontend is organised around reusable React components and application modules.

A typical structure includes:

```text
frontend/
│
├── public/
│
├── src/
│   ├── assets/
│   ├── components/
│   ├── pages/
│   ├── services/
│   ├── hooks/
│   ├── context/
│   ├── utils/
│   ├── App.jsx
│   └── main.jsx
│
├── .env.example
├── index.html
├── package.json
├── pnpm-lock.yaml
└── vite.config.js
```

Refer to the actual source directories when navigating or extending the implementation.

---

## 8. React and Vite Configuration

This project uses React with Vite for fast development and production builds.

Vite provides:

- Fast development startup.
- Hot Module Replacement (HMR).
- Efficient dependency handling.
- Optimised production bundling.

The React integration supports modern React development workflows.

### Available React Plugins

Two official React plugins are available in the Vite ecosystem:

- [@vitejs/plugin-react](https://github.com/vitejs/vite-plugin-react/blob/main/packages/plugin-react) — uses Oxc for its React integration and transformation workflow.
- [@vitejs/plugin-react-swc](https://github.com/vitejs/vite-plugin-react/blob/main/packages/plugin-react-swc) — uses SWC.

Use the plugin configured in the project's existing Vite configuration unless there is a specific reason to change it.

---

## 9. React Compiler

The React Compiler is not enabled by default in the underlying Vite React template because of its potential impact on development and build performance.

If you intend to enable it, consult the official documentation:

[React Compiler Installation Guide](https://react.dev/learn/react-compiler/installation)

---

## 10. Code Quality and Linting

SANIVOX uses Oxlint as part of its code-quality tooling.

Oxlint helps identify potential code issues and maintain consistency during development.

For production-scale development, consider:

- TypeScript adoption.
- Type-aware linting.
- Consistent component conventions.
- Reusable application services.
- Automated testing.
- Error handling.
- Accessible interface patterns.

### TypeScript Migration

For projects requiring stronger type safety and maintainability, consider the official Vite React TypeScript template:

[Vite React TypeScript Template](https://github.com/vitejs/vite/tree/main/packages/create-vite/template-react-ts)

---

## 11. Development Guidelines

When contributing to the SANIVOX frontend:

- Build reusable React components.
- Keep components focused and maintainable.
- Separate API communication from presentation logic.
- Use consistent naming conventions.
- Maintain responsive layouts.
- Provide meaningful loading and error states.
- Avoid hardcoding production API endpoints.
- Validate user inputs.
- Keep sensitive credentials out of frontend code.
- Document significant architectural changes.

All new functionality should maintain consistency with the existing application architecture and design system.

---

## 12. Contributing

Contributions from frontend developers, UI/UX designers, data visualisation specialists and other technical collaborators are welcome.

### Contribution Workflow

1. Fork the repository.
2. Create a feature branch.
3. Implement your changes.
4. Test the application.
5. Commit your changes.
6. Submit a pull request.

Example:

```bash
git checkout -b feature/new-dashboard-module
git add .
git commit -m "feat: improve dashboard experience"
git push origin feature/new-dashboard-module
```

Please ensure that contributions are well documented and tested before submitting pull requests.

---

## 13. Deployment

The SANIVOX frontend is deployed on Vercel.

**Live application:**

https://sanivox-health-sytem.vercel.app/

For production deployment:

1. Connect the GitHub repository to Vercel.
2. Set the frontend project directory to `frontend`, if deploying from the repository root.
3. Configure the appropriate build command.
4. Configure the output directory as `dist`.
5. Set the production `VITE_API_BASE_URL`.
6. Deploy the application.
7. Verify frontend-to-backend connectivity.

Ensure that the backend is accessible and configured to accept requests from the deployed frontend.

---

## 14. Important Notes

- The frontend is an analytical interface, not a clinical diagnostic application.
- The current demonstration dataset is synthetic.
- Analytical visualisations should not be interpreted as verified national healthcare statistics.
- AI-assisted responses should be independently evaluated.
- Production API configuration must use the correct backend origin.
- Private credentials must never be exposed through frontend environment variables.

---

## 15. Useful Resources

- [SANIVOX Live Application](https://sanivox-health-sytem.vercel.app/)
- [SANIVOX GitHub Repository](https://github.com/phil-code-dotcom/sanivox-health-sytem)
- [React Documentation](https://react.dev/)
- [Vite Documentation](https://vite.dev/)
- [Tailwind CSS Documentation](https://tailwindcss.com/docs)
- [Recharts Documentation](https://recharts.org/)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [PNPM Documentation](https://pnpm.io/)

---

<p align="center">
  <strong>SANIVOX</strong>
  <br/>
  Health System Resilience. Recovery. Performance Intelligence.
  <br/><br/>
  <em>Building a clearer understanding of healthcare systems through data and technology.</em>
</p>


