import { BrowserRouter, Routes, Route, Link } from 'react-router-dom';
import CardPage from './pages/CardPage';

function App() {
  return (
    <BrowserRouter>
      <div className="app">
        <header className="header">
          <div className="header-content">
            <Link to="/" className="logo">
              Baxity
            </Link>
            <nav>
              <Link to="/">Гифт-карта</Link>
            </nav>
          </div>
        </header>
        <main className="main">
          <Routes>
            <Route path="/" element={<CardPage />} />
          </Routes>
        </main>
      </div>
    </BrowserRouter>
  );
}

export default App;
