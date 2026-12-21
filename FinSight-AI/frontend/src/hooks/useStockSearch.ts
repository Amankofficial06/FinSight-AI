import {useEffect,useState} from 'react'
import {searchStocks} from '../services/marketApi'
import type {StockSearchResult} from '../types/market'
type Result={query:string;results:StockSearchResult[];error:string|null}
export function useStockSearch(query:string){
  const normalized=query.trim()
  const [result,setResult]=useState<Result>({query:'',results:[],error:null})
  useEffect(()=>{
    if(normalized.length<2)return
    const controller=new AbortController()
    const timer=window.setTimeout(async()=>{
      try{
        const response=await searchStocks(normalized,10,controller.signal)
        if(!controller.signal.aborted)setResult({query:normalized,results:response.results,error:null})
      }catch(err){
        if(!controller.signal.aborted)setResult({query:normalized,results:[],error:err instanceof Error?err.message:'Unable to search stocks'})
      }
    },500)
    return()=>{window.clearTimeout(timer);controller.abort()}
  },[normalized])
  if(normalized.length<2)return {results:[],loading:false,error:null}
  return result.query===normalized?{results:result.results,loading:false,error:result.error}:{results:[],loading:true,error:null}
}
