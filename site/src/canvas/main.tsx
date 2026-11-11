import {createRoot} from 'react-dom/client';
import {ReactFlowProvider} from '@xyflow/react';
import '@xyflow/react/dist/style.css';
import Workbench from './Workbench';
createRoot(document.getElementById('canvas-root')!).render(<ReactFlowProvider><Workbench/></ReactFlowProvider>);
