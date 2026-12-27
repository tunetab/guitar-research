import React, {lazy, Suspense} from 'react';
import {createRoot} from 'react-dom/client';
import {BrowserRouter, Routes, Route, Navigate} from 'react-router-dom';
import './style.css';
import './product/studio.css';

const LearningStudio = lazy(() => import('./product/Studio').then(m => ({default: m.LearningStudio})));
const Generated = lazy(() => import('./GeneratedLesson').then(m => ({default:m.GeneratedLesson})));
const GeneratedIndex = lazy(() => import('./GeneratedLesson').then(m => ({default:m.GeneratedIndex})));
const Research = lazy(() => import('./Research').then(m => ({default: m.Research})));

class StartupBoundary extends React.Component<React.PropsWithChildren, {failed: boolean}> {
  state = {failed: false};
  static getDerivedStateFromError() { return {failed: true}; }
  render() {
    if (this.state.failed) return <main className="startup-message" role="alert">
      <h1>Не удалось открыть Guitar Lab</h1><p>Проверь соединение и попробуй загрузить страницу снова.</p>
      <button onClick={() => window.location.reload()}>Повторить загрузку</button>
    </main>;
    return this.props.children;
  }
}

function LessonPage() {
  return <Generated/>;
}

function App() {
  return <StartupBoundary><Suspense fallback={<main className="startup-message" role="status">Загрузка Guitar Lab…</main>}>
    <BrowserRouter><Routes><Route path="/lessons/:lessonId/:stage" element={<LessonPage/>}/><Route path="/generated" element={<GeneratedIndex/>}/><Route path="/generated/:id" element={<Generated/>}/><Route path="/generated/:id/explore" element={<Generated/>}/><Route path="/research/*" element={import.meta.env.VITE_PUBLIC_DEMO === 'true' ? <Navigate to="/" replace/> : <Research/>}/><Route path="/*" element={<LearningStudio/>}/></Routes></BrowserRouter>
  </Suspense></StartupBoundary>;
}
createRoot(document.getElementById('root')!).render(<App/>);
