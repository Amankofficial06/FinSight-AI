import { useState } from 'react'

import {
  Search,
  LoaderCircle,
  X,
  AlertCircle,
  TrendingUp,
} from 'lucide-react'

import { useStockSearch } from '../../hooks/useStockSearch'

import type { StockSearchResult } from '../../types/market'


interface StockSearchProps {
  onSelect: (stock: StockSearchResult) => void
}


export default function StockSearch({
  onSelect,
}: StockSearchProps) {

  const [query, setQuery] = useState('')
  const [isOpen, setIsOpen] = useState(false)

  const { results, loading, error } = useStockSearch(
    isOpen ? query : '',
  )


  function handleSelect(stock: StockSearchResult) {

    setQuery(stock.symbol)
    setIsOpen(false)

    onSelect(stock)
  }


  function handleClear() {

    setQuery('')
    setIsOpen(false)
  }


  return (

    <div
      className="relative w-full"
      onBlur={(event) => {
        if (
          !event.currentTarget.contains(
            event.relatedTarget,
          )
        ) {
          setIsOpen(false)
        }
      }}
      onKeyDown={(event) => {
        if (event.key === 'Escape') {
          setIsOpen(false)
        }
      }}
    >

      {/* Search Input */}

      <div className="flex items-center gap-3 rounded-xl border border-slate-700 bg-slate-900 px-4 py-3 focus-within:border-emerald-500">

        <Search
          size={20}
          className="shrink-0 text-slate-400"
        />

        <input
          type="text"
          value={query}
          maxLength={100}
          aria-label="Search stocks"
          placeholder="Search stocks, companies or symbols..."
          autoComplete="off"

          onChange={(event) => {
            setQuery(event.target.value)
            setIsOpen(true)
          }}

          onFocus={() => setIsOpen(true)}

          className="w-full bg-transparent text-sm text-white outline-none placeholder:text-slate-500"
        />

        {loading && (
          <LoaderCircle
            size={18}
            className="shrink-0 animate-spin text-emerald-400"
          />
        )}

        {query && (
          <button
            type="button"
            onClick={handleClear}
            aria-label="Clear search"
            className="text-slate-400 hover:text-white"
          >
            <X size={18} />
          </button>
        )}

      </div>


      {/* Search Results Dropdown */}

      {isOpen && query.trim().length >= 2 && (

        <div className="absolute left-0 right-0 top-full z-50 mt-2 max-h-96 overflow-y-auto rounded-xl border border-slate-700 bg-slate-900 shadow-2xl">

          {/* Loading State */}

          {loading && (
            <div
              role="status"
              className="flex items-center gap-3 p-4 text-sm text-slate-400"
            >
              <LoaderCircle
                size={18}
                className="animate-spin"
              />

              Searching financial instruments...
            </div>
          )}


          {/* Error State */}

          {!loading && error && (
            <div
              role="alert"
              className="flex items-center gap-3 p-4 text-sm text-red-400"
            >
              <AlertCircle
                size={18}
                className="shrink-0"
              />

              {error}
            </div>
          )}


          {/* Empty State */}

          {!loading && !error && results.length === 0 && (
            <div className="p-5 text-center text-sm text-slate-400">
              No matching stocks found.
            </div>
          )}


          {/* Search Results */}

          {!loading && !error && results.map((stock) => (

            <button
              key={stock.symbol}
              type="button"
              onClick={() => handleSelect(stock)}
              className="flex w-full items-center gap-3 border-b border-slate-800 px-4 py-3 text-left transition-colors last:border-b-0 hover:bg-slate-800 focus:bg-slate-800 focus:outline-none"
            >

              <div className="rounded-lg bg-emerald-500/10 p-2">

                <TrendingUp
                  size={18}
                  className="text-emerald-400"
                />

              </div>

              <div className="min-w-0 flex-1">

                <div className="font-semibold text-white">
                  {stock.symbol}
                </div>

                <div className="truncate text-xs text-slate-400">
                  {stock.name}
                </div>

              </div>

              <div className="text-right">

                <div className="text-xs text-slate-300">
                  {stock.exchange || 'Unknown exchange'}
                </div>

                <div className="text-xs text-slate-500">
                  {stock.quote_type}
                </div>

              </div>

            </button>

          ))}

        </div>

      )}

    </div>

  )
}