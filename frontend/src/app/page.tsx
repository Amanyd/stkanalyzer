"use client";

import { useState, useRef, useEffect } from "react";
import { Plus, Mic, AudioLines, Search, PenSquare, RefreshCw, ChevronDown, ChevronRight, CheckCircle2, Sparkles, ArrowUp, Activity, X, Globe, TrendingUp, TrendingDown, Users, Building, Info, MessageSquare } from "lucide-react";
import TradingViewChart from "./TradingViewChart";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

export default function Home() {
  // App State
  const [selectedTicker, setSelectedTicker] = useState<{symbol: string, name: string} | null>(null);
  const [searchQuery, setSearchQuery] = useState("");
  const [isSearchFocused, setIsSearchFocused] = useState(false);
  const [searchResults, setSearchResults] = useState<{symbol: string, name: string}[]>([]);
  
  // Dashboard Data State
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  const [quoteData, setQuoteData] = useState<any>(null);
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  const [peersData, setPeersData] = useState<any[]>([]);
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  const [newsData, setNewsData] = useState<any[]>([]);
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  const [analystData, setAnalystData] = useState<any>(null);
  const [loadingDashboard, setLoadingDashboard] = useState(false);

  // Chat State
  const [isChatOpen, setIsChatOpen] = useState(false);
  const [input, setInput] = useState("");
  const [messages, setMessages] = useState<{role: string, content: string, thinking?: string[], ticker?: string}[]>([]);
  const [loading, setLoading] = useState(false);
  const [isThinkingExpanded, setIsThinkingExpanded] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  // Fetch search results when query changes
  useEffect(() => {
    if (searchQuery.trim().length < 2) {
      setTimeout(() => setSearchResults([]), 0);
      return;
    }
    const timer = setTimeout(async () => {
      try {
        const res = await fetch(`http://127.0.0.1:8000/api/search?q=${searchQuery}`);
        const data = await res.json();
        if (data.results) {
          setSearchResults(data.results);
        }
      } catch (e) {
        // eslint-disable-next-line @typescript-eslint/no-unused-vars
        const err = e;
      }
    }, 300);
    return () => clearTimeout(timer);
  }, [searchQuery]);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages.length, isChatOpen]);

  const handleStockSelect = async (stock: {symbol: string, name: string}) => {
    setSelectedTicker(stock);
    setSearchQuery("");
    setIsSearchFocused(false);
    setLoadingDashboard(true);
    setQuoteData(null);
    setPeersData([]);
    setNewsData([]);
    setAnalystData(null);

    try {
      const [quoteRes, peersRes, newsRes, analystRes] = await Promise.all([
        fetch(`http://127.0.0.1:8000/api/quote?ticker=${stock.symbol}`).then(r => r.json()),
        fetch(`http://127.0.0.1:8000/api/peers?ticker=${stock.symbol}`).then(r => r.json()),
        fetch(`http://127.0.0.1:8000/api/news?ticker=${stock.symbol}`).then(r => r.json()),
        fetch(`http://127.0.0.1:8000/api/analyst?ticker=${stock.symbol}`).then(r => r.json()),
      ]);

      if (!quoteRes.error) setQuoteData(quoteRes);
      if (!peersRes.error) setPeersData(peersRes.peers || []);
      if (!newsRes.error) setNewsData(newsRes.news || []);
      if (!analystRes.error) setAnalystData(analystRes);

    } catch (e) {
      console.error("Error fetching dashboard data:", e);
    } finally {
      setLoadingDashboard(false);
    }
  };

  const handleAnalyze = () => {
    setIsChatOpen(true);
    if (messages.length === 0) {
      sendMessage(`Generate a full institutional report for ${selectedTicker?.symbol}`);
    }
  };

  const sendMessage = async (overrideInput?: string) => {
    const text = overrideInput || input;
    if (!text.trim()) return;
    
    const userMsg = { role: "user", content: text };
    setMessages((prev) => [...prev, userMsg, { role: "agent", content: "", thinking: [] }]);
    setInput("");
    setLoading(true);
    setIsThinkingExpanded(true);

    try {
      const response = await fetch("http://127.0.0.1:8000/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: text })
      });
      
      if (!response.body) throw new Error("No response body");
      
      const reader = response.body.getReader();
      const decoder = new TextDecoder("utf-8");
      let buffer = "";
      
      while (true) {
        const { done, value } = await reader.read();
        if (done) {
            if (buffer.trim()) {
                const lines = buffer.split('\n');
                for (const line of lines) {
                    if (line.startsWith('data: ')) {
                        const dataStr = line.replace('data: ', '');
                        if (!dataStr.trim()) continue;
                        try { 
                           const data = JSON.parse(dataStr);
                           if (data.type === 'message') {
                             setMessages(prev => {
                               const newMsgs = [...prev];
                               const lastMsg = { ...newMsgs[newMsgs.length - 1] };
                               if (lastMsg.role === 'agent') {
                                  lastMsg.content += data.content;
                                  newMsgs[newMsgs.length - 1] = lastMsg;
                               }
                               return newMsgs;
                             });
                           } else if (data.type === 'done') {
                             setLoading(false);
                           }
                        } catch(e) {}
                    }
                }
            }
            break;
        }
        
        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split('\n');
        buffer = lines.pop() || "";
        
        for (const line of lines) {
          if (line.startsWith('data: ')) {
            const dataStr = line.replace('data: ', '');
            if (!dataStr.trim()) continue;
            
            try {
              const data = JSON.parse(dataStr);
              if (data.type === 'thinking') {
                setMessages(prev => {
                  const newMsgs = [...prev];
                  const lastMsg = { ...newMsgs[newMsgs.length - 1] }; // Deep clone to trigger re-render
                  if (lastMsg.role === 'agent') {
                     // Deduplicate steps
                     if (!lastMsg.thinking?.includes(data.content)) {
                        lastMsg.thinking = [...(lastMsg.thinking || []), data.content];
                     }
                     newMsgs[newMsgs.length - 1] = lastMsg;
                  }
                  return newMsgs;
                });
              } else if (data.type === 'ticker') {
                setMessages(prev => {
                  const newMsgs = [...prev];
                  const lastMsg = { ...newMsgs[newMsgs.length - 1] };
                  if (lastMsg.role === 'agent') {
                     lastMsg.ticker = data.content;
                     newMsgs[newMsgs.length - 1] = lastMsg;
                  }
                  return newMsgs;
                });
              } else if (data.type === 'message') {
                setMessages(prev => {
                  const newMsgs = [...prev];
                  const lastMsg = { ...newMsgs[newMsgs.length - 1] };
                  if (lastMsg.role === 'agent') {
                     lastMsg.content += data.content;
                     newMsgs[newMsgs.length - 1] = lastMsg;
                  }
                  return newMsgs;
                });
                setIsThinkingExpanded(false);
              } else if (data.type === 'done') {
                setLoading(false);
              }
            } catch (e) {
              console.error("Parse error on chunk:", dataStr, e);
            }
          }
        }
      }
    } catch (error) {
      setMessages((prev) => {
        const newMsgs = [...prev];
        newMsgs[newMsgs.length - 1].content = "Error communicating with the backend.";
        return newMsgs;
      });
    } finally {
      setLoading(false);
    }
  };

  const formatCurrency = (val: number | string | undefined) => {
      if (val === undefined || val === null || val === "N/A") return "---";
      const num = Number(val);
      if (isNaN(num)) return val;
      if (num >= 10000000) return `₹${(num / 10000000).toFixed(2)} Cr`;
      if (num >= 100000) return `₹${(num / 100000).toFixed(2)} L`;
      return `₹${num.toFixed(2)}`;
  };

  const formatNumber = (val: number | string | undefined) => {
      if (val === undefined || val === null || val === "N/A") return "---";
      const num = Number(val);
      if (isNaN(num)) return val;
      if (num >= 1000000) return `${(num / 1000000).toFixed(2)}M`;
      if (num >= 1000) return `${(num / 1000).toFixed(2)}K`;
      return num.toFixed(2);
  };

  return (
    <div className="flex h-screen bg-[#000000] text-[#ececec] font-sans overflow-hidden">
      {/* App Sidebar */}
      <div className="w-[60px] bg-[#000000] flex flex-col items-center py-4 justify-between h-full border-r border-[#1e1e1e] z-50 shrink-0">
         <div className="space-y-6 flex flex-col items-center">
             <div className="w-8 h-8 rounded-lg bg-emerald-500/20 flex items-center justify-center mb-4">
                 <Sparkles size={18} className="text-emerald-500" />
             </div>
             <div onClick={() => setSelectedTicker(null)} className="p-2 hover:bg-[#1e1e1e] rounded-lg cursor-pointer transition-colors text-emerald-500">
                <Activity size={22} />
             </div>
             <div className="p-2 hover:bg-[#1e1e1e] rounded-lg cursor-pointer transition-colors text-[#888888]">
                <Search size={22} />
             </div>
         </div>
         <div className="w-8 h-8 rounded-full bg-emerald-500/20 flex items-center justify-center text-[11px] text-emerald-500 font-bold border border-emerald-500/30">
            AY
         </div>
      </div>

      {/* Main Container */}
      <div className="flex-1 flex flex-col relative h-full min-w-0">
        
        {/* Top Navbar */}
        <div className="h-16 flex items-center justify-between px-8 border-b border-[#1e1e1e] bg-[#050505] shrink-0">
          <div className="flex items-center space-x-3 text-sm font-medium text-[#888]">
             <span>Antigravity Finance</span>
             <ChevronRight size={14} className="text-[#444]" />
             <span className="text-white">{selectedTicker ? selectedTicker.symbol : 'Dashboard'}</span>
          </div>
          
          <div className="flex items-center space-x-4 flex-1 justify-center max-w-xl">
             <div className="relative w-full">
                <Search size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-[#666]" />
                <input
                  type="text"
                  placeholder="Search for stocks, crypto, and more..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  onFocus={() => setIsSearchFocused(true)}
                  onBlur={() => setTimeout(() => setIsSearchFocused(false), 200)}
                  className="w-full bg-[#111] border border-[#333] rounded-md pl-9 pr-4 py-2 text-sm focus:outline-none focus:border-emerald-500 transition-colors placeholder-[#666]"
                />
                {isSearchFocused && searchResults.length > 0 && (
                  <div className="absolute top-full mt-1 w-full bg-[#111] border border-[#333] rounded-lg shadow-2xl overflow-hidden z-50">
                    {searchResults.map((stock) => (
                      <div 
                        key={stock.symbol}
                        onMouseDown={() => handleStockSelect(stock)}
                        className="px-4 py-2 hover:bg-[#1e1e1e] cursor-pointer flex justify-between items-center"
                      >
                        <span className="font-medium">{stock.symbol}</span>
                        <span className="text-xs text-[#888]">{stock.name}</span>
                      </div>
                    ))}
                  </div>
                )}
             </div>
          </div>
          
          <div className="w-32 flex justify-end">
            <button className="text-xs font-semibold px-3 py-1.5 rounded-md border border-[#333] hover:bg-[#111] transition-colors flex items-center gap-2">
                <Globe size={14} /> Share
            </button>
          </div>
        </div>

        {/* Dashboard Content */}
        <div className="flex-1 overflow-y-auto overflow-x-hidden bg-[#050505]">
          {!selectedTicker ? (
             <div className="w-full h-full flex flex-col items-center justify-center p-8">
                 <div className="w-16 h-16 rounded-2xl bg-[#111] border border-[#333] flex items-center justify-center mb-6">
                     <Activity size={32} className="text-emerald-500" />
                 </div>
                 <h1 className="text-3xl font-medium mb-8 tracking-tight text-white">Search for a company to begin</h1>
                 <div className="flex gap-4 mt-4 flex-wrap justify-center max-w-2xl">
                    {[{ symbol: "RELIANCE.NS", name: "Reliance" }, { symbol: "HDFCBANK.NS", name: "HDFC" }, { symbol: "TCS.NS", name: "TCS" }].map(stock => (
                      <button 
                        key={stock.symbol} 
                        onClick={() => handleStockSelect(stock)}
                        className="px-6 py-2 rounded-md border border-[#333] bg-[#111] hover:bg-[#222] text-sm text-[#aaa] transition-colors"
                      >
                        {stock.symbol} - {stock.name}
                      </button>
                    ))}
                 </div>
             </div>
          ) : (
             <div className="max-w-[1400px] mx-auto w-full p-8 flex gap-8">
                 
                 {/* Left Column (Main Focus) */}
                 <div className="flex-1 flex flex-col min-w-0">
                    
                    {/* Header Details */}
                    <div className="flex items-center gap-4 mb-6">
                        <div className="w-12 h-12 bg-[#111] border border-[#333] rounded-lg flex items-center justify-center font-bold text-lg text-emerald-500">
                            {selectedTicker.symbol.substring(0,2)}
                        </div>
                        <div>
                            <h1 className="text-2xl font-bold tracking-tight text-white">{selectedTicker.name || selectedTicker.symbol}</h1>
                            <div className="flex items-center gap-2 text-xs text-[#888] mt-1 font-medium">
                                <span>{selectedTicker.symbol}</span>
                                <span>•</span>
                                <span>{quoteData?.exchange || "NSE"}</span>
                                <span>•</span>
                                <span className="flex items-center gap-1"><img src="https://flagcdn.com/w20/in.png" alt="IN" className="w-3" /></span>
                            </div>
                        </div>
                    </div>

                    {/* Price and Chart Section */}
                    <div className="mb-6">
                        <div className="flex items-baseline gap-3 mb-1">
                            <span className="text-3xl font-bold">{quoteData?.currentPrice ? `₹${quoteData.currentPrice.toFixed(2)}` : '---'}</span>
                            {quoteData?.changePercent !== undefined && (
                                <span className={`text-lg font-medium flex items-center ${quoteData.changePercent >= 0 ? 'text-emerald-500' : 'text-red-500'}`}>
                                    {quoteData.changePercent >= 0 ? <ArrowUp size={16} className="mr-1" /> : <ArrowUp size={16} className="mr-1 rotate-180" />}
                                    ₹{Math.abs(quoteData.changeAbs).toFixed(2)} ({Math.abs(quoteData.changePercent).toFixed(2)}%)
                                </span>
                            )}
                        </div>
                        <div className="text-xs text-[#666] mb-4">At close: Today GMT+5:30</div>
                        
                        <div className="w-full h-[400px] bg-[#0a0a0a] border border-[#1e1e1e] rounded-xl overflow-hidden relative">
                           {loadingDashboard ? (
                               <div className="w-full h-full flex items-center justify-center text-[#666]">Loading chart...</div>
                           ) : (
                               <TradingViewChart ticker={selectedTicker.symbol} />
                           )}
                        </div>
                    </div>

                    {/* Core Stats Grid */}
                    <div className="grid grid-cols-4 gap-y-6 gap-x-8 py-6 border-y border-[#1e1e1e] mb-8">
                        <div>
                            <div className="text-xs text-[#888] mb-1">Prev Close</div>
                            <div className="font-medium text-sm">{quoteData?.previousClose ? `₹${quoteData.previousClose.toFixed(2)}` : '---'}</div>
                        </div>
                        <div>
                            <div className="text-xs text-[#888] mb-1">Market Cap</div>
                            <div className="font-medium text-sm">{formatCurrency(quoteData?.marketCap)}</div>
                        </div>
                        <div>
                            <div className="text-xs text-[#888] mb-1">Open</div>
                            <div className="font-medium text-sm">{quoteData?.open ? `₹${quoteData.open.toFixed(2)}` : '---'}</div>
                        </div>
                        <div>
                            <div className="text-xs text-[#888] mb-1">Trailing P/E</div>
                            <div className="font-medium text-sm">{quoteData?.peRatio ? quoteData.peRatio.toFixed(2) : '---'}</div>
                        </div>
                        <div>
                            <div className="text-xs text-[#888] mb-1">Day Range</div>
                            <div className="font-medium text-sm">{quoteData?.dayLow && quoteData?.dayHigh ? `₹${quoteData.dayLow.toFixed(2)} - ₹${quoteData.dayHigh.toFixed(2)}` : '---'}</div>
                        </div>
                        <div>
                            <div className="text-xs text-[#888] mb-1">Dividend Yield</div>
                            <div className="font-medium text-sm">{quoteData?.dividendYield ? `${(quoteData.dividendYield * 100).toFixed(2)}%` : '---'}</div>
                        </div>
                        <div>
                            <div className="text-xs text-[#888] mb-1">52W Range</div>
                            <div className="font-medium text-sm">{quoteData?.fiftyTwoWeekLow && quoteData?.fiftyTwoWeekHigh ? `₹${quoteData.fiftyTwoWeekLow.toFixed(2)} - ₹${quoteData.fiftyTwoWeekHigh.toFixed(2)}` : '---'}</div>
                        </div>
                        <div>
                            <div className="text-xs text-[#888] mb-1">EPS</div>
                            <div className="font-medium text-sm">{quoteData?.eps ? `₹${quoteData.eps.toFixed(2)}` : '---'}</div>
                        </div>
                        <div>
                            <div className="text-xs text-[#888] mb-1">Volume</div>
                            <div className="font-medium text-sm">{formatNumber(quoteData?.volume)}</div>
                        </div>
                    </div>

                    {/* Stories & Analysis */}
                    <div>
                        <h3 className="text-lg font-semibold mb-4 text-white">Stories & Analysis</h3>
                        <div className="grid grid-cols-2 gap-4">
                            {newsData.slice(0, 4).map((news, i) => (
                                <div key={i} className="bg-[#111] border border-[#1e1e1e] p-4 rounded-xl flex gap-4 hover:border-[#333] transition-colors cursor-pointer group">
                                    <div className="flex-1 flex flex-col justify-between">
                                        <h4 className="text-sm font-medium leading-snug group-hover:text-emerald-400 transition-colors line-clamp-3">{news.title}</h4>
                                        <div className="flex items-center gap-2 mt-3 text-xs text-[#666]">
                                            <div className="w-4 h-4 bg-[#222] rounded-full flex items-center justify-center overflow-hidden">
                                                <Globe size={10} className="text-[#888]" />
                                            </div>
                                            <span>{news.publisher}</span>
                                            <span>•</span>
                                            <span>{new Date(news.published_at * 1000).toLocaleDateString()}</span>
                                        </div>
                                    </div>
                                    {news.thumbnail_url && (
                                        <div className="w-24 h-24 shrink-0 rounded-lg overflow-hidden bg-[#222]">
                                            <img src={news.thumbnail_url} alt="" className="w-full h-full object-cover" />
                                        </div>
                                    )}
                                </div>
                            ))}
                            {newsData.length === 0 && (
                                <div className="col-span-2 text-sm text-[#666] py-4">No recent stories found.</div>
                            )}
                        </div>
                    </div>
                 </div>

                 {/* Right Sidebar */}
                 <div className="w-[350px] shrink-0 flex flex-col gap-8">
                     
                     {/* Company Info */}
                     <div className="bg-[#0a0a0a] border border-[#1e1e1e] rounded-xl p-5">
                         <div className="space-y-3 mb-4">
                             <div className="flex justify-between items-center text-sm">
                                 <span className="text-[#888]">Symbol</span>
                                 <span className="font-medium">{selectedTicker.symbol}</span>
                             </div>
                             <div className="flex justify-between items-center text-sm">
                                 <span className="text-[#888]">CEO</span>
                                 <span className="font-medium text-right max-w-[180px] truncate">{quoteData?.ceo || "N/A"}</span>
                             </div>
                             <div className="flex justify-between items-center text-sm">
                                 <span className="text-[#888]">Employees</span>
                                 <span className="font-medium">{formatNumber(quoteData?.fullTimeEmployees)}</span>
                             </div>
                             <div className="flex justify-between items-center text-sm">
                                 <span className="text-[#888]">Sector</span>
                                 <span className="font-medium text-right">{quoteData?.sector || "N/A"}</span>
                             </div>
                             <div className="flex justify-between items-center text-sm">
                                 <span className="text-[#888]">Industry</span>
                                 <span className="font-medium text-right truncate max-w-[180px]">{quoteData?.industry || "N/A"}</span>
                             </div>
                             <div className="flex justify-between items-center text-sm">
                                 <span className="text-[#888]">Exchange</span>
                                 <span className="font-medium text-right truncate max-w-[180px]">{quoteData?.exchange || "N/A"}</span>
                             </div>
                         </div>
                         <div className="text-xs text-[#888] leading-relaxed line-clamp-6">
                             {quoteData?.longBusinessSummary || "No description available."}
                         </div>
                     </div>

                     {/* Analyst Estimates */}
                     <div className="bg-[#0a0a0a] border border-[#1e1e1e] rounded-xl p-5">
                         <h3 className="text-sm font-semibold mb-4 flex items-center justify-between">
                            Analyst Estimates
                            <span className="text-xs font-normal text-emerald-500 bg-emerald-500/10 px-2 py-0.5 rounded-full">{analystData?.recommendation || "N/A"}</span>
                         </h3>
                         {analystData && !analystData.error ? (
                             <div className="space-y-4">
                                 <div className="flex justify-between items-center text-xs">
                                     <span className="text-[#888]">Target High</span>
                                     <span className="font-medium text-emerald-400">₹{analystData.target_high}</span>
                                 </div>
                                 <div className="w-full h-1.5 bg-[#111] rounded-full overflow-hidden">
                                     <div className="h-full bg-emerald-500 w-full"></div>
                                 </div>
                                 
                                 <div className="flex justify-between items-center text-xs">
                                     <span className="text-[#888]">Target Mean</span>
                                     <span className="font-medium text-white">₹{analystData.target_mean}</span>
                                 </div>
                                 <div className="w-full h-1.5 bg-[#111] rounded-full overflow-hidden relative">
                                     <div className="h-full bg-white w-2/3"></div>
                                 </div>
                                 
                                 <div className="flex justify-between items-center text-xs">
                                     <span className="text-[#888]">Target Low</span>
                                     <span className="font-medium text-red-400">₹{analystData.target_low}</span>
                                 </div>
                                 <div className="w-full h-1.5 bg-[#111] rounded-full overflow-hidden relative">
                                     <div className="h-full bg-red-500 w-1/3"></div>
                                 </div>
                             </div>
                         ) : (
                             <div className="text-xs text-[#666]">No analyst consensus available.</div>
                         )}
                     </div>

                     {/* Peers */}
                     <div className="bg-[#0a0a0a] border border-[#1e1e1e] rounded-xl p-5">
                         <h3 className="text-sm font-semibold mb-4">Peers</h3>
                         <div className="space-y-3">
                             {peersData.map(peer => (
                                 <div key={peer.symbol} onClick={() => handleStockSelect({symbol: peer.symbol, name: peer.name})} className="flex items-center justify-between p-2 hover:bg-[#111] rounded-lg cursor-pointer transition-colors border border-transparent hover:border-[#222]">
                                     <div className="flex items-center gap-3">
                                         <div className="w-8 h-8 rounded bg-[#111] flex items-center justify-center text-[10px] font-bold text-[#888] shrink-0 border border-[#222]">
                                             {peer.symbol.substring(0,2)}
                                         </div>
                                         <div className="flex flex-col overflow-hidden">
                                             <span className="text-sm font-medium truncate">{peer.name}</span>
                                             <span className="text-xs text-[#666]">{peer.symbol}</span>
                                         </div>
                                     </div>
                                     <div className="flex flex-col items-end shrink-0 pl-2">
                                         <span className="text-sm font-medium">₹{peer.price?.toFixed(2)}</span>
                                         <span className={`text-xs ${peer.changePercent >= 0 ? 'text-emerald-500' : 'text-red-500'}`}>
                                             {peer.changePercent > 0 ? '+' : ''}{peer.changePercent?.toFixed(2)}%
                                         </span>
                                     </div>
                                 </div>
                             ))}
                             {peersData.length === 0 && (
                                 <div className="text-xs text-[#666]">No peers found.</div>
                             )}
                         </div>
                     </div>
                     
                     {/* Analyze Action Box */}
                     <div className="bg-emerald-500/5 border border-emerald-500/20 rounded-xl p-5 relative overflow-hidden group cursor-pointer" onClick={handleAnalyze}>
                         <div className="absolute -right-4 -top-4 w-24 h-24 bg-emerald-500/10 rounded-full blur-2xl group-hover:bg-emerald-500/20 transition-colors"></div>
                         <h3 className="text-sm font-semibold mb-2 text-emerald-400 flex items-center gap-2">
                            <Sparkles size={16} /> Deep Dive Analysis
                         </h3>
                         <p className="text-xs text-[#888] mb-4 leading-relaxed">
                            Generate a full institutional-grade research report with multi-agent debate and risk scoring.
                         </p>
                         <button className="w-full py-2 bg-emerald-500 text-black text-sm font-semibold rounded-lg hover:bg-emerald-400 transition-colors">
                            Analyze Now
                         </button>
                     </div>

                 </div>
             </div>
          )}
        </div>
      </div>

      {/* Squeezed Chat Panel if open */}
      {isChatOpen && selectedTicker && (
        <div className="w-[450px] bg-[#050505] border-l border-[#1e1e1e] shadow-2xl flex flex-col z-50 shrink-0">
           <div className="h-16 flex items-center justify-between px-5 border-b border-[#1e1e1e] shrink-0">
              <div className="flex items-center gap-2">
                <div className="w-7 h-7 rounded bg-emerald-500/10 flex items-center justify-center border border-emerald-500/20">
                  <Sparkles size={14} className="text-emerald-500" />
                </div>
                <div>
                   <div className="font-semibold text-sm">AI Research Agent</div>
                   <div className="text-[10px] text-[#888]">Analyzing {selectedTicker.symbol}</div>
                </div>
              </div>
              <div className="flex gap-2">
                 <button onClick={() => setMessages([])} className="p-1.5 hover:bg-[#111] rounded text-[#888] hover:text-white transition-colors">
                   <RefreshCw size={16} />
                 </button>
                 <button onClick={() => setIsChatOpen(false)} className="p-1.5 hover:bg-[#111] rounded text-[#888] hover:text-white transition-colors">
                   <X size={18} />
                 </button>
              </div>
           </div>

           <div className="flex-1 overflow-y-auto px-5 py-6 scroll-smooth bg-[#0a0a0a]">
             {messages.length === 0 ? (
               <div className="text-center text-[#666] mt-10 text-sm">
                  Starting analysis...
               </div>
             ) : (
               <div className="space-y-6">
                 {messages.map((msg, idx) => (
                   <div key={idx} className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
                     {msg.role === 'user' ? (
                         <div className="max-w-[85%] rounded-2xl rounded-tr-sm px-4 py-2.5 bg-emerald-500 text-black shadow-sm">
                             <div className="whitespace-pre-wrap text-[14px] font-medium">{msg.content}</div>
                         </div>
                     ) : (
                         <div className="max-w-[100%] flex flex-col gap-2 w-full">
                             {/* Thinking Mode UI */}
                             {msg.thinking && msg.thinking.length > 0 && (
                               <div className="mb-2 bg-[#111] border border-[#222] rounded-xl p-3 shadow-inner">
                                 <button 
                                   onClick={() => setIsThinkingExpanded(!isThinkingExpanded)}
                                   className="flex items-center justify-between w-full text-xs text-[#888] hover:text-[#ececec] transition-colors font-medium tracking-wide uppercase"
                                 >
                                   <div className="flex items-center gap-2">
                                      <Activity size={12} className="text-emerald-500" />
                                      Execution Log
                                   </div>
                                   {isThinkingExpanded ? <ChevronDown size={14} /> : <ChevronRight size={14} />}
                                 </button>
                                 
                                 {isThinkingExpanded && (
                                   <div className="mt-3 space-y-2 text-xs text-[#888]">
                                     {msg.thinking.map((step, sIdx) => (
                                       <div key={sIdx} className="flex items-start gap-2">
                                         <CheckCircle2 size={12} className="mt-[2px] text-emerald-500 shrink-0" />
                                         <span className="leading-relaxed">{step}</span>
                                       </div>
                                     ))}
                                     {loading && idx === messages.length - 1 && (
                                       <div className="flex items-center gap-2 text-emerald-500 mt-2">
                                         <RefreshCw size={12} className="animate-spin" />
                                         <span>Processing data...</span>
                                       </div>
                                     )}
                                   </div>
                                 )}
                               </div>
                             )}

                             {/* Final Content */}
                             {msg.content && (
                               <div className="whitespace-pre-wrap leading-relaxed text-[14px] prose prose-invert prose-sm max-w-none prose-p:leading-relaxed prose-pre:bg-[#111] prose-pre:border prose-pre:border-[#222] prose-headings:text-white prose-a:text-emerald-400">
                                 <ReactMarkdown remarkPlugins={[remarkGfm]}>
                                   {msg.content}
                                 </ReactMarkdown>
                               </div>
                             )}
                         </div>
                     )}
                   </div>
                 ))}
                 <div ref={messagesEndRef} />
               </div>
             )}
           </div>

           <div className="p-4 border-t border-[#1e1e1e] bg-[#050505]">
             <div className="bg-[#111] border border-[#333] rounded-xl p-1 pl-3 flex items-end focus-within:border-emerald-500 transition-colors">
                 <textarea
                   value={input}
                   onChange={(e) => setInput(e.target.value)}
                   onKeyDown={(e) => {
                     if(e.key === 'Enter' && !e.shiftKey) {
                       e.preventDefault();
                       sendMessage();
                     }
                   }}
                   placeholder="Ask a follow-up..."
                   className="flex-1 bg-transparent border-none outline-none text-[14px] text-white placeholder-[#666] max-h-32 min-h-[36px] py-2.5 resize-none"
                   rows={1}
                 />
                 <div className="p-1 shrink-0">
                   <button 
                     onClick={() => sendMessage()}
                     disabled={!input.trim()}
                     className={`w-8 h-8 rounded-lg flex items-center justify-center transition-colors ${input.trim() ? 'bg-emerald-500 text-black hover:bg-emerald-600' : 'bg-[#222] text-[#666]'}`}
                   >
                       <ArrowUp size={16} />
                   </button>
                 </div>
             </div>
           </div>
        </div>
      )}
    </div>
  );
}
