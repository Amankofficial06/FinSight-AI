"""Optional CPU LSTM. Import torch only if this model is requested."""
import numpy as np
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import mean_absolute_error,mean_squared_error
from app.analytics.financial import finite


def lstm_forecast(df,lookback=20):
    try:
        import torch
        from torch import nn
    except ImportError as exc:
        raise ValueError("LSTM requires optional PyTorch dependency") from exc
    c=df.close.to_numpy(dtype=float)
    if len(c)<150:
        raise ValueError("LSTM requires at least 150 daily closes")
    # Sequence of returns through close at i; target return at i+1.
    returns=np.diff(c)/c[:-1]
    windows=np.stack([returns[i-lookback:i] for i in range(lookback,len(returns))])
    targets=returns[lookback:]
    indices=np.arange(lookback,len(c)-1)
    split=int(len(targets)*.8)
    if split<50 or len(targets)-split<10:
        raise ValueError("Not enough LSTM training or holdout examples")
    def fit(x,y):
        torch.manual_seed(42)
        scaler=StandardScaler().fit(x.reshape(-1,1))
        xx=torch.tensor(scaler.transform(x.reshape(-1,1)).reshape(-1,lookback,1),dtype=torch.float32)
        yy=torch.tensor(y.reshape(-1,1),dtype=torch.float32)
        class Net(nn.Module):
            def __init__(self):
                super().__init__()
                self.lstm=nn.LSTM(1,16,batch_first=True)
                self.out=nn.Linear(16,1)
            def forward(self,seq):
                hidden,_=self.lstm(seq)
                return self.out(hidden[:,-1,:])
        model=Net()
        optim=torch.optim.Adam(model.parameters(),lr=.003)
        loss_fn=nn.MSELoss()
        for _ in range(15):
            for start in range(0,len(xx),64):
                optim.zero_grad()
                loss=loss_fn(model(xx[start:start+64]),yy[start:start+64])
                loss.backward()
                optim.step()
        def predict(x):
            model.eval()
            transformed=scaler.transform(x.reshape(-1,1)).reshape(-1,lookback,1)
            with torch.no_grad():
                return model(torch.tensor(transformed,dtype=torch.float32)).numpy().ravel()
        return predict
    predict=fit(windows[:split],targets[:split])
    test_idx=indices[split:]
    prev=c[test_idx]
    actual=c[test_idx+1]
    estimates=np.maximum(0,prev*(1+predict(windows[split:])))
    q=float(np.quantile(np.abs(actual-estimates),.9))
    final_predict=fit(windows,targets)
    next_price=max(0,float(c[-1]*(1+final_predict(returns[-lookback:].reshape(1,-1))[0])))
    return {"model":"lstm","train_count":split,"test_count":len(targets)-split,"last_date":df.date.iloc[-1],"last_close":finite(c[-1]),
        "next_session_price":finite(next_price),"mae":finite(mean_absolute_error(actual,estimates)),"rmse":finite(np.sqrt(mean_squared_error(actual,estimates))),
        "baseline_mae":finite(mean_absolute_error(actual,prev)),"error_band":[finite(max(0,next_price-q)),finite(next_price+q)],"features":{},
        "evaluation":[{"date":df.date.iloc[i+1],"actual":finite(a),"prediction":finite(e),"baseline":finite(b)} for i,a,e,b in zip(test_idx,actual,estimates,prev)],
        "method":"20-session return windows; fixed chronological 80/20 holdout, training-only scaling, persistence baseline. Refit on all labeled windows for next estimate. Empirical error band is not a guaranteed interval."}
