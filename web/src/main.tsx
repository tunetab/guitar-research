import React from 'react';
import {createRoot} from 'react-dom/client';
import {BrowserRouter, Routes, Route} from 'react-router-dom';
import {Research} from './Research';
import {LearningStudio} from './product/Studio';
import './style.css';
import './product/studio.css';

function App() {
  return <BrowserRouter><Routes><Route path="/research/*" element={<Research/>}/><Route path="/*" element={<LearningStudio/>}/></Routes></BrowserRouter>;
}
createRoot(document.getElementById('root')!).render(<App/>);
