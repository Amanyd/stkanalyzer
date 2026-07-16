import React, { useEffect, useRef, memo } from 'react';

interface TradingViewChartProps {
  ticker: string;
}

function TradingViewChart({ ticker }: TradingViewChartProps) {
  const container = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!container.current) return;
    
    // Clear previous widget
    container.current.innerHTML = '';
    
    // Convert .NS or .BO tickers to TradingView format
    let tvSymbol = ticker;
    if (ticker.endsWith('.NS')) {
      tvSymbol = `NSE:${ticker.replace('.NS', '')}`;
    } else if (ticker.endsWith('.BO')) {
      tvSymbol = `BSE:${ticker.replace('.BO', '')}`;
    } else if (!ticker.includes(':')) {
       // fallback for US stocks or similar
       tvSymbol = ticker;
    }

    const script = document.createElement("script");
    script.src = "https://s3.tradingview.com/external-embedding/embed-widget-advanced-chart.js";
    script.type = "text/javascript";
    script.async = true;
    script.innerHTML = `
      {
        "autosize": true,
        "symbol": "${tvSymbol}",
        "interval": "D",
        "timezone": "Asia/Kolkata",
        "theme": "dark",
        "style": "1",
        "locale": "en",
        "enable_publishing": false,
        "backgroundColor": "rgba(10, 10, 10, 1)",
        "gridColor": "rgba(30, 30, 30, 1)",
        "hide_top_toolbar": false,
        "hide_legend": false,
        "save_image": false,
        "container_id": "tradingview_chart",
        "support_host": "https://www.tradingview.com"
      }`;
    
    container.current.appendChild(script);
    
    return () => {
        if (container.current) {
            container.current.innerHTML = '';
        }
    };
  }, [ticker]);

  return (
    <div className="w-full h-full p-2 bg-[#0a0a0a] flex flex-col">
        <div className="tradingview-widget-container" ref={container} style={{ height: "100%", width: "100%" }}>
          <div className="tradingview-widget-container__widget" style={{ height: "calc(100% - 32px)", width: "100%" }}></div>
        </div>
    </div>
  );
}

export default memo(TradingViewChart);
