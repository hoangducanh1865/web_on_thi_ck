import { render } from 'preact';
import { lazy, Suspense } from 'preact/compat';
import { useRoute } from './router.js';
import { Header } from './views/Header.jsx';
import { Home } from './views/Home.jsx';
import { Subject } from './views/Subject.jsx';
import './styles.css';

// The quiz chunk brings the KaTeX stylesheet, so the first page stays light.
const Quiz = lazy(() => import('./views/Quiz.jsx'));
const Review = lazy(() => import('./views/Review.jsx'));
const Reader = lazy(() => import('./views/Reader.jsx'));
const Learn = lazy(() => import('./views/Learn.jsx'));

function App() {
  const [section, subject, page, arg] = useRoute();
  let view = <Home />;
  if (section === 'g' && subject) view = <Home key={subject} group={subject} />;
  if (section === 's' && subject) {
    if (page === 'quiz') view = <Quiz key={subject} subject={subject} />;
    else if (page === 'review') view = <Review key={arg} subject={subject} attemptId={arg} />;
    else if (page === 'read') view = <Reader key={arg} subject={subject} id={arg} />;
    else if (page === 'learn') view = <Learn key={arg ?? 'picked'} subject={subject} only={arg} />;
    else view = <Subject key={subject} subject={subject} />;
  }
  return (
    <>
      <Header subject={section === 's' && subject} />
      <main>
        <Suspense fallback={<p class="muted loading">Đang tải…</p>}>{view}</Suspense>
      </main>
    </>
  );
}

render(<App />, document.getElementById('app'));
