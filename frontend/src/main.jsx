// console.log('[main.jsx] Starting app, root element:', document.getElementById('root'));

import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import App from './App.jsx'

const rootEl = document.getElementById('root');
// console.log('[main.jsx] Root element found:', rootEl);

createRoot(rootEl).render(
  <StrictMode>
    <App />
  </StrictMode>,
);

// console.log('[main.jsx] Render called');