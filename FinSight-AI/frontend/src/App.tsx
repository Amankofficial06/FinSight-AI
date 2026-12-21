import {BrowserRouter,Routes,Route,Navigate} from 'react-router-dom'
import MainLayout from './components/layout/MainLayout'
import Dashboard from './pages/Dashboard'
import Compare from './pages/Compare'
import PaperTrading from './pages/PaperTrading'
import StockAnalysis from './pages/StockAnalysis'
import Assistant from './pages/Assistant'
import {Predictions,RiskAnalysis} from './pages/Analytics'
import Sentiment from './pages/Sentiment'
import {Portfolio,Watchlist,Settings} from './pages/Workspace'

export default function App(){
  return <BrowserRouter><Routes><Route path="/" element={<MainLayout/>}>
    <Route index element={<Dashboard/>}/>
    <Route path="stocks" element={<StockAnalysis/>}/>
    <Route path="compare" element={<Compare/>}/>
    <Route path="assistant" element={<Assistant/>}/>
    <Route path="predictions" element={<Predictions/>}/>
    <Route path="sentiment" element={<Sentiment/>}/>
    <Route path="portfolio" element={<Portfolio/>}/>
    <Route path="paper" element={<PaperTrading/>}/>
    <Route path="watchlist" element={<Watchlist/>}/>
    <Route path="risk" element={<RiskAnalysis/>}/>
    <Route path="settings" element={<Settings/>}/>
    <Route path="*" element={<Navigate to="/" replace/>}/>
  </Route></Routes></BrowserRouter>
}
