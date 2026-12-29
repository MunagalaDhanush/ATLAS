import '@fontsource-variable/cabin/wdth.css';
import '@fontsource/hammersmith-one/latin-400.css';
import '@fontsource/overpass-mono/latin-400.css';
import { createRoot } from 'react-dom/client';
import { App } from './App.tsx';
import { ErrorScreen } from './components/ErrorScreen.tsx';
import './styles/base.css';
import './styles/home.css';
import './styles/work.css';

createRoot(document.getElementById('root')!).render(<ErrorScreen><App /></ErrorScreen>);
