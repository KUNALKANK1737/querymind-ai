
import { useState } from "react";

import {
  Activity,
  BrainCircuit,
  Code,
  Copy,
  Database,
  History,
  LayoutDashboard,
  Play,
  Plus,
  Settings,
  Sparkles,
  Zap,
} from "lucide-react";

type Column = {
  name: string;
  data_type: string;
};

type Pagination = {
  page: number;
  page_size: number;
  total_rows: number;
  total_pages: number;
};

function App() {
  const [question, setQuestion] = useState("");
  const [sql, setSql] = useState("");
  const [results, setResults] = useState<Record<string, unknown>[]>([]);
  const [columns, setColumns] = useState<Column[]>([]);
  const [pagination, setPagination] = useState<Pagination | null>(null);
  const [responseTime, setResponseTime] = useState<number | null>(null);

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [copied, setCopied] = useState(false);

  const runQuery = async () => {
    if (!question.trim()) {
      setError("Please enter a question first.");
      return;
    }

    setLoading(true);
    setError("");
    setSql("");
    setResults([]);
    setColumns([]);
    setPagination(null);
    setResponseTime(null);
    setCopied(false);

    const startTime = performance.now();

    try {
      const response = await fetch(
        "http://127.0.0.1:8000/api/v1/query",
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({
            question: question.trim(),
            page: 1,
            page_size: 10,
          }),
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || data.error || "Query failed.");
      }

      setResponseTime(
        Math.round(performance.now() - startTime)
      );

      setSql(data.sql);
      setResults(data.results);
      setColumns(data.columns);
      setPagination(data.pagination);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Something went wrong."
      );
    } finally {
      setLoading(false);
    }
  };

  const copySQL = async () => {
    if (!sql) return;

    try {
      await navigator.clipboard.writeText(sql);
      setCopied(true);

      window.setTimeout(() => setCopied(false), 2000);
    } catch {
      setError("Unable to copy SQL. Please copy it manually.");
    }
  };

  const resetQuery = () => {
    setQuestion("");
    setSql("");
    setResults([]);
    setColumns([]);
    setPagination(null);
    setResponseTime(null);
    setError("");
    setCopied(false);
  };

  // PostgreSQL numeric data types
  const numericTypes = [
    "int2",
    "int4",
    "int8",
    "smallint",
    "integer",
    "bigint",
    "serial",
    "bigserial",
    "numeric",
    "decimal",
    "real",
    "float4",
    "float8",
    "double precision",
    "money",
  ];

  const numericColumns = columns.filter((column) => {
    const dataType = column.data_type.toLowerCase().trim();

    return numericTypes.some(
      (type) => dataType === type || dataType.startsWith(`${type}(`)
    );
  });

  const analytics = [
    {
      label: "Total Rows",
      value:
        pagination !== null
          ? pagination.total_rows.toLocaleString()
          : "—",
      description: "Matching database records",
      icon: Activity,
    },
    {
      label: "Response Time",
      value:
        responseTime !== null
          ? `${responseTime.toLocaleString()} ms`
          : "—",
      description: "API response duration",
      icon: Zap,
    },
    {
      label: "Columns Analyzed",
      value: columns.length.toString(),
      description: "Returned data fields",
      icon: Database,
    },
    {
      label: "Numeric Fields",
      value: numericColumns.length.toString(),
      description: "Numeric columns detected",
      icon: BrainCircuit,
    },
  ];

  return (
    <div className="min-h-screen bg-[#080b14] text-slate-100">
      {/* Sidebar */}
      <aside className="fixed inset-y-0 left-0 hidden w-64 border-r border-white/[0.07] bg-[#0b0f1a] p-5 lg:flex lg:flex-col">
        <div className="flex items-center gap-3 px-2 py-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-violet-500/15 text-violet-400">
            <BrainCircuit size={23} />
          </div>

          <div>
            <h1 className="text-lg font-bold">
              QueryMind<span className="text-violet-400">.</span>
            </h1>

            <p className="text-[10px] uppercase tracking-[0.2em] text-slate-500">
              AI Analytics
            </p>
          </div>
        </div>

        <button
          onClick={resetQuery}
          className="mt-9 flex items-center justify-center gap-2 rounded-xl bg-violet-600 px-4 py-3 text-sm font-semibold transition hover:bg-violet-500"
        >
          <Plus size={17} /> New query
        </button>

        <p className="mb-3 mt-9 px-3 text-[10px] font-semibold uppercase tracking-[0.2em] text-slate-600">
          Workspace
        </p>

        <nav className="space-y-2">
          <div className="flex items-center gap-3 rounded-lg bg-violet-500/10 px-3 py-3 text-sm text-violet-300">
            <LayoutDashboard size={18} /> Overview
          </div>

          <div className="flex items-center gap-3 rounded-lg px-3 py-3 text-sm text-slate-400 hover:bg-white/5">
            <Database size={18} /> Database
          </div>

          <div className="flex items-center gap-3 rounded-lg px-3 py-3 text-sm text-slate-400 hover:bg-white/5">
            <History size={18} /> Query history
          </div>
        </nav>

        <p className="mb-3 mt-9 px-3 text-[10px] font-semibold uppercase tracking-[0.2em] text-slate-600">
          Preferences
        </p>

        <div className="flex items-center gap-3 rounded-lg px-3 py-3 text-sm text-slate-400 hover:bg-white/5">
          <Settings size={18} /> Settings
        </div>

        <div className="mt-auto rounded-xl border border-violet-400/15 bg-violet-500/[0.07] p-4">
          <div className="mb-2 flex items-center gap-2 text-violet-300">
            <Zap size={16} />
            <span className="text-xs font-semibold">AI Engine</span>
          </div>

          <p className="text-xs leading-5 text-slate-500">
            Your intelligent data assistant.
          </p>

          <div className="mt-3 flex items-center gap-2 text-[10px] text-emerald-400">
            <span className="h-1.5 w-1.5 rounded-full bg-emerald-400" />
            Ready for queries
          </div>
        </div>
      </aside>

      {/* Main area */}
      <main className="lg:ml-64">
        {/* Header */}
        <header className="flex h-[76px] items-center justify-between border-b border-white/[0.07] px-5 sm:px-9">
          <div>
            <p className="text-xs text-slate-500">
              Workspace / Overview
            </p>

            <h2 className="mt-1 text-sm font-semibold">
              Dashboard
            </h2>
          </div>

          <div className="flex items-center gap-4">
            <div className="flex h-9 w-9 items-center justify-center rounded-full border border-violet-400/30 bg-violet-500/15 text-sm font-bold text-violet-300">
              Q
            </div>
          </div>
        </header>

        <section className="p-6 sm:p-9">
          {/* Welcome */}
          <div className="mb-3 flex items-center gap-2 text-xs text-violet-300">
            <Sparkles size={15} /> YOUR INTELLIGENT DATA WORKSPACE
          </div>

          <h1 className="text-3xl font-semibold tracking-tight sm:text-4xl">
            Welcome to QueryMind
            <span className="text-violet-400">.</span>
          </h1>

          <p className="mt-3 text-sm text-slate-500">
            Turn questions into insights. Let your data speak.
          </p>

          {/* Dynamic Analytics Cards */}
          <div className="mt-9 grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
            {analytics.map((stat) => {
              const Icon = stat.icon;

              return (
                <div
                  key={stat.label}
                  className="rounded-2xl border border-white/[0.07] bg-[#101522] p-5 transition duration-300 hover:-translate-y-1 hover:border-violet-400/30"
                >
                  <div className="flex items-center justify-between">
                    <p className="text-xs text-slate-400">
                      {stat.label}
                    </p>

                    <div className="rounded-lg bg-violet-500/10 p-2 text-violet-300">
                      <Icon size={18} />
                    </div>
                  </div>

                  <div className="mt-5">
                    <h3 className="text-2xl font-semibold tracking-tight">
                      {stat.value}
                    </h3>

                    <p className="mt-2 text-xs text-slate-500">
                      {stat.description}
                    </p>
                  </div>
                </div>
              );
            })}
          </div>

          {/* SQL Query Workspace */}
          <div className="mt-10">
            <div className="mb-5">
              <h2 className="text-lg font-semibold text-white">
                AI Query Workspace
              </h2>

              <p className="mt-1 text-xs text-slate-500">
                Ask questions about your data in plain English.
              </p>
            </div>

            <div className="grid grid-cols-1 gap-5 xl:grid-cols-2">
              {/* Natural Language Input */}
              <div className="rounded-2xl border border-white/[0.07] bg-[#101522] p-5">
                <div className="mb-4 flex items-center gap-2">
                  <Sparkles size={17} className="text-violet-400" />

                  <h3 className="text-sm font-semibold">
                    Ask your database
                  </h3>
                </div>

                <textarea
                  value={question}
                  onChange={(e) => setQuestion(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) {
                      runQuery();
                    }
                  }}
                  placeholder="Example: Show me the top 10 customers by total spending..."
                  className="h-36 w-full resize-none rounded-xl border border-white/10 bg-[#080b14] p-4 text-sm text-slate-200 outline-none placeholder:text-slate-600 focus:border-violet-500/50"
                />

                <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
                  <span className="text-xs text-slate-500">
                    Powered by QueryMind AI
                  </span>

                  <div className="flex flex-wrap gap-2">
                    <button
                      onClick={() =>
                        setQuestion(
                          "Show me the top 10 customers by total spending"
                        )
                      }
                      disabled={loading}
                      className="rounded-xl border border-white/10 px-4 py-2.5 text-xs font-semibold text-slate-300 transition hover:bg-white/5 disabled:opacity-50"
                    >
                      Load example
                    </button>

                    <button
                      onClick={runQuery}
                      disabled={loading}
                      className="flex items-center gap-2 rounded-xl bg-violet-600 px-4 py-2.5 text-xs font-semibold transition hover:bg-violet-500 disabled:cursor-not-allowed disabled:opacity-50"
                    >
                      <Play size={14} />
                      {loading ? "Generating..." : "Run Query"}
                    </button>
                  </div>
                </div>

                <p className="mt-3 text-[10px] text-slate-600">
                  Tip: Press Ctrl + Enter to run your query.
                </p>
              </div>

              {/* SQL Preview */}
              <div className="overflow-hidden rounded-2xl border border-white/[0.07] bg-[#101522]">
                <div className="flex items-center justify-between border-b border-white/[0.07] px-5 py-4">
                  <div className="flex items-center gap-2">
                    <Code size={17} className="text-violet-400" />

                    <h3 className="text-sm font-semibold">
                      SQL Preview
                    </h3>
                  </div>

                  <span
                    className={`rounded-md px-2 py-1 text-[10px] ${
                      sql
                        ? "bg-emerald-400/10 text-emerald-400"
                        : "bg-white/5 text-slate-500"
                    }`}
                  >
                    {sql ? "Generated" : "Waiting"}
                  </span>
                </div>

                <div className="min-h-[144px] overflow-x-auto p-5">
                  {loading ? (
                    <p className="text-xs text-violet-300">
                      Generating SQL with AI...
                    </p>
                  ) : sql ? (
                    <pre className="whitespace-pre-wrap break-words text-xs leading-7 text-violet-200">
                      {sql}
                    </pre>
                  ) : (
                    <p className="text-xs leading-7 text-slate-600">
                      Your generated SQL query will appear here after you
                      run a question.
                    </p>
                  )}
                </div>

                <div className="flex items-center justify-between border-t border-white/[0.07] px-5 py-4">
                  <span className="text-xs text-slate-500">
                    PostgreSQL
                  </span>

                  <button
                    onClick={copySQL}
                    disabled={!sql}
                    className="flex items-center gap-2 rounded-lg border border-white/10 px-3 py-2 text-xs text-slate-300 transition hover:bg-white/5 disabled:cursor-not-allowed disabled:opacity-40"
                  >
                    <Copy size={13} />
                    {copied ? "Copied!" : "Copy SQL"}
                  </button>
                </div>
              </div>
            </div>
          </div>

          {/* Error Message */}
          {error && (
            <div className="mt-6 rounded-xl border border-red-400/20 bg-red-400/10 p-4 text-sm text-red-300">
              {error}
            </div>
          )}

          {/* Query Results */}
          <div className="mt-10">
            <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
              <div>
                <h2 className="text-lg font-semibold text-white">
                  Query Results
                </h2>

                <p className="mt-1 text-xs text-slate-500">
                  Results returned from your PostgreSQL database.
                </p>
              </div>

              {pagination && (
                <span className="rounded-lg border border-violet-400/20 bg-violet-500/10 px-3 py-2 text-xs text-violet-300">
                  {pagination.total_rows} total records
                </span>
              )}
            </div>

            <div className="overflow-hidden rounded-2xl border border-white/[0.07] bg-[#101522]">
              {!sql && !loading ? (
                <div className="flex min-h-[180px] flex-col items-center justify-center p-6 text-center">
                  <div className="mb-3 rounded-xl bg-violet-500/10 p-3 text-violet-400">
                    <Database size={24} />
                  </div>

                  <p className="text-sm font-medium text-slate-300">
                    No results yet
                  </p>

                  <p className="mt-2 text-xs text-slate-500">
                    Submit a question above to explore your database.
                  </p>
                </div>
              ) : loading ? (
                <div className="flex min-h-[180px] items-center justify-center gap-3 text-sm text-violet-300">
                  <span className="h-4 w-4 animate-spin rounded-full border-2 border-violet-400/30 border-t-violet-400" />
                  Fetching database results...
                </div>
              ) : results.length === 0 ? (
                <div className="p-8 text-center text-sm text-slate-400">
                  Query executed successfully, but no rows were returned.
                </div>
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full min-w-[600px] text-left">
                    <thead className="border-b border-white/[0.07] bg-white/[0.02]">
                      <tr className="text-[11px] uppercase tracking-wider text-slate-500">
                        {columns.map((column) => (
                          <th
                            key={column.name}
                            className="px-6 py-4 font-medium"
                            title={column.data_type}
                          >
                            <div>{column.name}</div>

                            <div className="mt-1 text-[9px] font-normal normal-case tracking-normal text-slate-600">
                              {column.data_type}
                            </div>
                          </th>
                        ))}
                      </tr>
                    </thead>

                    <tbody className="divide-y divide-white/[0.05]">
                      {results.map((row, rowIndex) => (
                        <tr
                          key={rowIndex}
                          className="transition hover:bg-white/[0.025]"
                        >
                          {columns.map((column) => (
                            <td
                              key={column.name}
                              className="px-6 py-4 text-xs text-slate-300"
                            >
                              {row[column.name] === null ||
                              row[column.name] === undefined
                                ? "NULL"
                                : String(row[column.name])}
                            </td>
                          ))}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>

            {/* Pagination Information */}
            {pagination && (
              <div className="mt-4 flex flex-wrap items-center justify-between gap-2 text-xs text-slate-500">
                <span>
                  Page {pagination.page} of {pagination.total_pages}
                </span>

                <span>
                  Showing {results.length} of {pagination.total_rows} records
                </span>
              </div>
            )}
          </div>
        </section>
      </main>
    </div>
  );
}

export default App;
