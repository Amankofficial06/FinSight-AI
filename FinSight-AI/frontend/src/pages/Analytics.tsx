import {useState} from 'react'
import {useSearchParams} from 'react-router-dom'
import {Heading,Section,Status,Metric,SymbolForm,Source} from '../components/common/UI'
import {fmt,pct,tone} from '../utils/formatters'
import FinancialChart,{type Point} from '../components/charts/FinancialChart'
import {useResource} from '../hooks/useResource'
import {enc} from '../services/client'

type Response<T>={symbol:string;source:string;as_of:string;result:T}
type Forecast={model:string;train_count:number;test_count:number;next_session_price:number;last_close:number;mae:number;rmse:number;baseline_mae:number;error_band:number[];features:Record<string,number>;evaluation:Point[];method:string}
type Risk={observations:number;total_return_pct:number;annual_volatility_pct:number;max_drawdown_pct:number;daily_var95_pct:number;sharpe_zero_rf:number|null;method:string}
type Backtest={return_pct:number;benchmark_pct:number;max_drawdown_pct:number;trades:number;curve:Point[];method:string}

export function Predictions(){
  const [params]=useSearchParams()
  const initial=params.get('symbol')||'AAPL'
  const [model,setModel]=useState('random_forest')
  const [run,setRun]=useState<{symbol:string;model:string}|null>(null)
  const response=useResource<Response<Forecast>>(run?'/api/analytics/forecast/'+enc(run.symbol)+'?model='+run.model:null)
  const r=response.data?.result
  return <div className="page-stack"><Heading title="Forecast lab" description="Evaluate next-session ML forecasts on chronological holdout data."/>
  <Section title="Model configuration"><SymbolForm initial={initial} button="Train & evaluate" onSubmit={symbol=>setRun({symbol,model})}><label>Model<select value={model} onChange={e=>setModel(e.target.value)}><option value="random_forest">Random forest</option><option value="linear">Linear regression</option><option value="xgboost">XGBoost (optional install)</option><option value="lstm">LSTM (optional PyTorch)</option></select></label></SymbolForm><p className="source">Two years of historical daily data. Models train on demand; there is no guaranteed predictive advantage.</p></Section>
  <Status loading={response.loading} error={response.error}/>{r&&<><Section title={response.data?.symbol+' · '+r.model.replaceAll('_',' ')}><div className="metrics-grid"><Metric label="Last close" value={fmt(r.last_close)}/><Metric label="Estimated next session" value={fmt(r.next_session_price)}/><Metric label="Empirical error band" value={fmt(r.error_band[0])+' – '+fmt(r.error_band[1])}/><Metric label="Holdout MAE" value={fmt(r.mae)}/><Metric label="Persistence MAE" value={fmt(r.baseline_mae)}/><Metric label="Holdout RMSE" value={fmt(r.rmse)}/><Metric label="Training samples" value={r.train_count}/><Metric label="Test samples" value={r.test_count}/></div><p className="body-copy">{r.mae<r.baseline_mae?'The selected model outperformed persistence on this holdout by MAE.':'The selected model did not outperform persistence on this holdout by MAE.'}</p><Source asOf={response.data?.as_of}/></Section>
  <Section title="Out-of-sample evaluation"><FinancialChart points={r.evaluation} series={[{key:'actual',label:'Actual close',color:'#31d6a0'},{key:'prediction',label:'Predicted',color:'#90a4ff'},{key:'baseline',label:'Persistence',color:'#dcb26b'}]}/><p className="body-copy">{r.method}</p></Section>
  <Section title="Model feature weights"><div className="metrics-grid">{Object.entries(r.features).map(([k,v])=><Metric key={k} label={k} value={fmt(v,4)}/>)}</div><p className="source">{Object.keys(r.features).length?"Tree feature importance or linear coefficient, not causal explanations.":"Feature attribution is not implemented for LSTM."}</p></Section></>}
  </div>
}
export function RiskAnalysis(){
  const [params]=useSearchParams()
  const initial=params.get('symbol')||'AAPL'
  const [fast,setFast]=useState(20),[slow,setSlow]=useState(50),[fee,setFee]=useState(10)
  const [run,setRun]=useState<{symbol:string;fast:number;slow:number;fee:number}|null>(null)
  const r=useResource<Response<Risk>>(run?'/api/analytics/risk/'+enc(run.symbol):null)
  const b=useResource<Response<Backtest>>(run?'/api/analytics/backtest/'+enc(run.symbol)+'?fast='+run.fast+'&slow='+run.slow+'&fee_bps='+run.fee:null)
  const risk=r.data?.result,back=b.data?.result
  return <div className="page-stack"><Heading title="Risk & backtesting" description="Measure historical downside and simulate a rules-based strategy without real orders."/>
  <Section title="Simulation settings"><SymbolForm initial={initial} button="Run analysis" onSubmit={symbol=>setRun({symbol,fast,slow,fee})}><label>Fast SMA<input type="number" min="2" max="199" required value={fast} onChange={e=>setFast(+e.target.value)}/></label><label>Slow SMA<input type="number" min="3" max="200" required value={slow} onChange={e=>setSlow(+e.target.value)}/></label><label>Cost per side (bps)<input type="number" min="0" max="100" step="1" required value={fee} onChange={e=>setFee(+e.target.value)}/></label></SymbolForm></Section>
  <Section title="Historical risk (1 year)"><Status loading={r.loading} error={r.error}/>{risk&&<><div className="metrics-grid"><Metric label="Annualized volatility" value={pct(risk.annual_volatility_pct)}/><Metric label="Maximum drawdown" value={pct(risk.max_drawdown_pct)} colour={tone(risk.max_drawdown_pct)}/><Metric label="Daily historical VaR (95%)" value={pct(risk.daily_var95_pct)}/><Metric label="Sharpe (zero rf)" value={fmt(risk.sharpe_zero_rf)}/><Metric label="Historical return" value={pct(risk.total_return_pct)} colour={tone(risk.total_return_pct)}/><Metric label="Observations" value={risk.observations}/></div><p className="body-copy">{risk.method}</p><Source asOf={r.data?.as_of}/></>}</Section>
  <Section title="Strategy simulation (2 years)"><Status loading={b.loading} error={b.error}/>{back&&<><div className="metrics-grid"><Metric label="Strategy return" value={pct(back.return_pct)} colour={tone(back.return_pct)}/><Metric label="Buy & hold return" value={pct(back.benchmark_pct)} colour={tone(back.benchmark_pct)}/><Metric label="Maximum drawdown" value={pct(back.max_drawdown_pct)}/><Metric label="Trade count" value={back.trades}/></div><FinancialChart points={back.curve} series={[{key:'strategy',label:'SMA crossover',color:'#31d6a0'},{key:'benchmark',label:'Buy & hold',color:'#90a4ff'}]}/><p className="body-copy">{back.method} Starting balance: 10,000 units. Unadjusted prices omit dividends and can be affected by splits.</p><Source asOf={b.data?.as_of}/></>}</Section></div>
}
