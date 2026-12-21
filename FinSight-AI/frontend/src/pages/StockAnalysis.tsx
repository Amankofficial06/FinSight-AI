import {useState} from 'react'
import {useSearchParams,Link} from 'react-router-dom'
import StockSearch from '../components/market/StockSearch'
import FinancialChart,{type Point} from '../components/charts/FinancialChart'
import {Heading,Section,Metric,Status,Source} from '../components/common/UI'
import {fmt,compact,pct,tone} from '../utils/formatters'
import {useResource} from '../hooks/useResource'
import {enc,post} from '../services/client'
import type {HistoricalDataResponse,HistoricalPeriod,StockQuoteResponse,CompanyInfoResponse} from '../types/market'

export default function StockAnalysis(){
  const [params,setParams]=useSearchParams()
  const symbol=params.get('symbol')||'AAPL'
  const [period,setPeriod]=useState<HistoricalPeriod>('6mo')
  const [mode,setMode]=useState<'candle'|'line'>('candle')
  const [overlays,setOverlays]=useState(true)
  const [message,setMessage]=useState('')
  const q=useResource<StockQuoteResponse>('/api/market/quote/'+enc(symbol))
  const company=useResource<CompanyInfoResponse>('/api/market/company/'+enc(symbol))
  const history=useResource<HistoricalDataResponse>('/api/market/history/'+enc(symbol)+'?period='+period)
  const tech=useResource<{result:Point[]}>('/api/analytics/indicators/'+enc(symbol)+'?period='+period)
  const points=(history.data?.data||[]).map(p=>({...p,...tech.data?.result.find(x=>x.date===p.date)}))
  const last=tech.data?.result.at(-1)
  const quote=q.data
  async function watch(){setMessage('');try{await post('/api/watchlist',{symbol});setMessage('Added to watchlist.')}catch(e){setMessage(e instanceof Error?e.message:'Unable to add')}}
  return <div className="page-stack">
    <Heading title="Stock analysis" description="Explore price action, fundamentals and technical indicators."/>
    <StockSearch onSelect={s=>{setParams({symbol:s.symbol});setMessage('')}}/>
    <div className="quick-symbols">{['AAPL','MSFT','TSLA','RELIANCE.NS','INFY.NS','^NSEI'].map(s=><button key={s} className={s===symbol?'selected':''} onClick={()=>{setParams({symbol:s});setMessage('')}}>{s}</button>)}</div>
    <Section title={quote?.name||symbol} action={<button className="secondary" onClick={watch}>＋ Watchlist</button>}>
      <p className="muted">{symbol} · {quote?.exchange||'Exchange unavailable'} · {quote?.market_state||'Market status unavailable'}</p>
      <Status loading={q.loading} error={q.error}/>{message&&<p role="status" className="muted">{message} <Link to="/settings">Account</Link></p>}
      {quote&&<><div className="quote-main"><strong>{quote.currency||''} {fmt(quote.current_price)}</strong><span className={tone(quote.change_percent)}>{pct(quote.change_percent)} · {fmt(quote.price_change)}</span></div>
      <div className="metrics-grid"><Metric label="Previous close" value={fmt(quote.previous_close)}/><Metric label="Day high" value={fmt(quote.day_high)}/><Metric label="Day low" value={fmt(quote.day_low)}/><Metric label="Volume" value={compact(quote.volume)}/><Metric label="Market cap" value={compact(quote.market_cap)}/><Metric label="52-week range" value={fmt(quote.fifty_two_week_low)+' – '+fmt(quote.fifty_two_week_high)}/></div><Source asOf={quote.market_time}/></>}
    </Section>
    <Section title="Historical performance" action={<div className="segmented"><button className={mode==='candle'?'selected':''} onClick={()=>setMode('candle')}>Candles</button><button className={mode==='line'?'selected':''} onClick={()=>setMode('line')}>Line</button></div>}>
      <div className="chart-controls"><div className="segmented">{(['5d','1mo','3mo','6mo','1y','2y','5y'] as HistoricalPeriod[]).map(p=><button className={p===period?'selected':''} key={p} onClick={()=>setPeriod(p)}>{p.toUpperCase()}</button>)}</div><label className="check"><input type="checkbox" checked={overlays} onChange={e=>setOverlays(e.target.checked)}/> Moving averages</label></div>
      <Status loading={history.loading} error={history.error}/>{history.data&&<FinancialChart points={points} candles={mode==='candle'} volume series={[{key:'close',label:'Close',color:'#31d6a0'},...(overlays?[{key:'sma20',label:'SMA 20',color:'#f5bb65'},{key:'sma50',label:'SMA 50',color:'#839bff'}]:[])]}/>}
      <Source asOf={history.data?.data.at(-1)?.date}/><p className="source">Daily bars · Unadjusted prices · Latest daily bar may be incomplete.</p>
    </Section>
    <Section title="Technical indicators"><Status loading={tech.loading} error={tech.error}/>{last&&<><div className="metrics-grid">{[['SMA 20','sma20'],['SMA 50','sma50'],['EMA 20','ema20'],['RSI 14','rsi14'],['MACD','macd'],['MACD signal','macd_signal'],['Bollinger upper','bb_upper'],['Bollinger lower','bb_lower'],['ATR 14','atr14']].map(([label,k])=><Metric key={k} label={label} value={fmt(typeof last[k]==='number'?last[k]:null)}/>)}</div><FinancialChart points={tech.data?.result||[]} series={[{key:'rsi14',label:'RSI (14)',color:'#b8a5ff'}]} height={180}/><p className="source">Indicators need sufficient lookback history; unavailable values are shown as —.</p></>}</Section>
    <Section title="Company fundamentals"><Status loading={company.loading} error={company.error}/>{company.data&&<><div className="metrics-grid"><Metric label="Sector" value={company.data.sector||'—'}/><Metric label="Industry" value={company.data.industry||'—'}/><Metric label="Trailing P/E" value={fmt(company.data.trailing_pe)}/><Metric label="Forward P/E" value={fmt(company.data.forward_pe)}/><Metric label="Reported dividend yield" value={pct(company.data.dividend_yield_percent)}/><Metric label="Employees" value={compact(company.data.employees)}/></div><p className="body-copy">{company.data.description||'Company description unavailable.'}</p><Source/></>}</Section>
    <div className="quick-symbols"><Link className="secondary" to={'/predictions?symbol='+enc(symbol)}>Forecast</Link><Link className="secondary" to={'/risk?symbol='+enc(symbol)}>Risk &amp; backtest</Link><Link className="secondary" to={'/sentiment?symbol='+enc(symbol)}>News sentiment</Link></div>
  </div>
}
