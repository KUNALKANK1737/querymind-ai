import { useMemo, useState } from "react";

import {
  Activity,
  BrainCircuit,
  Code,
  Copy,
  Download,
  Database,
  History,
  LayoutDashboard,
  Play,
  Plus,
  Settings,
  Sparkles,
  Zap,
  BarChart3,
} from "lucide-react";

import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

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

type ChartType = "auto" | "bar" | "line" | "pie";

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
  const [chartType, setChartType] = useState<ChartType>("auto");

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
    setChartType("auto");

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

      setResponseTime(Math.round(performance.now() - startTime));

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

  const exportCSV = () => {
    if (columns.length === 0 || results.length === 0) return;

    const escapeCSV = (value: unknown) => {
      if (value === null || value === undefined) return "";

      const text = String(value);
      return /[",\r\n]/.test(text)
        ? `"${text.replace(/"/g, '""')}"`
        : text;
    };

    const headers = columns.map((column) => escapeCSV(column.name));
    const rows = results.map((row) =>
      columns.map((column) => escapeCSV(row[column.name])).join(",")
    );
    const csv = [headers.join(","), ...rows].join("\r\n");
    const blob = new Blob(["\uFEFF", csv], {
      type: "text/csv;charset=utf-8;",
    });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    const timestamp = new Date().toISOString().slice(0, 10);

    link.href = url;
    link.download = `querymind-results-${timestamp}.csv`;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);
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
    setChartType("auto");
  };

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
      (type) =>
        dataType === type ||
        dataType.startsWith(`${type}(`)
    );
  });

  // Identify category and numeric columns for chart generation.
  const categoryColumns = columns.filter(
    (column) => !numericColumns.some(
      (numericColumn) => numericColumn.name === column.name
    )
  );

  const chartData = useMemo(() => {
    return results.map((row) => {
      const formattedRow: Record<string, string | number> = {};

      columns.forEach((column) => {
        const value = row[column.name];

        if (numericColumns.some(
          (numericColumn) => numericColumn.name === column.name
        )) {
          const parsedValue = Number(value);

          formattedRow[column.name] =
            value === null || value === undefined || value === ""
              ? 0
              : Number.isFinite(parsedValue)
                ? parsedValue
                : 0;
        } else {
          formattedRow[column.name] =
            value === null || value === undefined
              ? "NULL"
              : String(value);
        }
      });

      return formattedRow;
    });
  }, [results, columns, numericColumns]);

  const isDateColumn = (name: string) => {
    const column = columns.find((item) => item.name === name);

    return (
      column?.data_type.toLowerCase().includes("date") ||
      column?.data_type.toLowerCase().includes("time") ||
      /date|time|month|year/i.test(name)
    );
  };

  const categoryColumn = categoryColumns[0]?.name;
  const valueColumn = numericColumns[0]?.name;

  const automaticChartType: ChartType = useMemo(() => {
    if (!categoryColumn || !valueColumn || chartData.length === 0) {
      return "auto";
    }

    if (isDateColumn(categoryColumn)) {
      return "line";
    }

    const uniqueCategories = new Set(
      chartData.map((row) => row[categoryColumn])
    ).size;

    if (uniqueCategories >= 2 && uniqueCategories <= 5) {
      return "pie";
    }

    return "bar";
  }, [categoryColumn, valueColumn, chartData]);

  const activeChartType =
    chartType === "auto" ? automaticChartType : chartType;

  const chartAvailable =
    Boolean(categoryColumn && valueColumn && chartData.length > 0);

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

  const chartColors = [
    "#8b5cf6",
    "#06b6d4",
    "#10b981",
    "#f59e0b",
    "#ec4899",
    "#6366f1",
    "#14b8a6",
    "#f97316",
  ];

  const chartSelectClass =
    "rounded-lg border border-white/10 bg-[#080b14] px-3 py-2 text-xs text-slate-300 outline-none focus:border-violet-500";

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

          {/* Analytics Cards */}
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

          {/* Query Workspace */}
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

          {/* Error */}
          {error && (
            <div className="mt-6 rounded-xl border border-red-400/20 bg-red-400/10 p-4 text-sm text-red-300">
              {error}
            </div>
          )}

          {/* Dynamic Analytics Visualization */}
          <div className="mt-10">
            <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
              <div>
                <div className="flex items-center gap-2">
                  <BarChart3 size={19} className="text-violet-400" />

                  <h2 className="text-lg font-semibold text-white">
                    Data Visualization
                  </h2>
                </div>

                <p className="mt-1 text-xs text-slate-500">
                  Automatically visualize your query results.
                </p>
              </div>

              {chartAvailable && (
                <select
                  value={chartType}
                  onChange={(e) =>
                    setChartType(e.target.value as ChartType)
                  }
                  className={chartSelectClass}
                >
                  <option value="auto">Auto select</option>
                  <option value="bar">Bar chart</option>
                  <option value="line">Line chart</option>
                  <option value="pie">Pie chart</option>
                </select>
              )}
            </div>

            <div className="rounded-2xl border border-white/[0.07] bg-[#101522] p-5">
              {!sql || loading ? (
                <div className="flex min-h-[280px] flex-col items-center justify-center text-center">
                  <BarChart3 size={35} className="mb-3 text-violet-400/60" />

                  <p className="text-sm font-medium text-slate-300">
                    Your chart will appear here
                  </p>

                  <p className="mt-2 text-xs text-slate-500">
                    Run a query to generate a visualization.
                  </p>
                </div>
              ) : !chartAvailable ? (
                <div className="flex min-h-[280px] items-center justify-center text-center text-sm text-slate-500">
                  This result does not contain a suitable category and numeric
                  column combination for chart generation.
                </div>
              ) : activeChartType === "auto" ? (
                <div className="flex min-h-[280px] items-center justify-center text-sm text-slate-500">
                  Automatic chart selection is unavailable for these results.
                  Try another chart type.
                </div>
              ) : (
                <>
                  <div className="mb-5 flex flex-wrap items-center justify-between gap-2">
                    <div>
                      <h3 className="text-sm font-semibold text-slate-200">
                        {activeChartType === "bar"
                          ? "Bar Chart"
                          : activeChartType === "line"
                            ? "Trend Analysis"
                            : "Distribution Analysis"}
                      </h3>

                      <p className="mt-1 text-xs text-slate-500">
                        {valueColumn} by {categoryColumn}
                      </p>
                    </div>

                    <span className="rounded-lg bg-violet-500/10 px-3 py-2 text-[10px] text-violet-300">
                      {results.length} data points
                    </span>
                  </div>

                  <div className="h-[320px] w-full">
                    <ResponsiveContainer width="100%" height="100%">
                      {activeChartType === "bar" ? (
                        <BarChart
                          data={chartData}
                          margin={{ top: 10, right: 20, left: 0, bottom: 45 }}
                        >
                          <CartesianGrid
                            strokeDasharray="3 3"
                            stroke="#263044"
                          />

                          <XAxis
                            dataKey={categoryColumn}
                            stroke="#64748b"
                            tick={{ fill: "#94a3b8", fontSize: 10 }}
                            angle={-25}
                            textAnchor="end"
                            interval={0}
                          />

                          <YAxis
                            stroke="#64748b"
                            tick={{ fill: "#94a3b8", fontSize: 10 }}
                          />

                          <Tooltip
                            contentStyle={{
                              backgroundColor: "#101522",
                              border: "1px solid #37305a",
                              borderRadius: "10px",
                              color: "#e2e8f0",
                            }}
                          />

                          <Legend />

                          <Bar
                            dataKey={valueColumn}
                            fill="#8b5cf6"
                            radius={[5, 5, 0, 0]}
                          />
                        </BarChart>
                      ) : activeChartType === "line" ? (
                        <LineChart
                          data={chartData}
                          margin={{ top: 10, right: 20, left: 0, bottom: 45 }}
                        >
                          <CartesianGrid
                            strokeDasharray="3 3"
                            stroke="#263044"
                          />

                          <XAxis
                            dataKey={categoryColumn}
                            stroke="#64748b"
                            tick={{ fill: "#94a3b8", fontSize: 10 }}
                            angle={-25}
                            textAnchor="end"
                          />

                          <YAxis
                            stroke="#64748b"
                            tick={{ fill: "#94a3b8", fontSize: 10 }}
                          />

                          <Tooltip
                            contentStyle={{
                              backgroundColor: "#101522",
                              border: "1px solid #37305a",
                              borderRadius: "10px",
                              color: "#e2e8f0",
                            }}
                          />

                          <Legend />

                          <Line
                            type="monotone"
                            dataKey={valueColumn}
                            stroke="#8b5cf6"
                            strokeWidth={3}
                            dot={{ fill: "#8b5cf6", r: 4 }}
                            activeDot={{ r: 7 }}
                          />
                        </LineChart>
                      ) : (
                        <PieChart>
                          <Pie
                            data={chartData}
                            dataKey={valueColumn}
                            nameKey={categoryColumn}
                            cx="50%"
                            cy="50%"
                            outerRadius={110}
                            innerRadius={55}
                            paddingAngle={3}
                            label={({ name, percent }) =>
                              `${String(name)} (${((percent ?? 0) * 100).toFixed(1)}%)`
                            }
                          >
                            {chartData.map((_, index) => (
                              <Cell
                                key={`cell-${index}`}
                                fill={chartColors[index % chartColors.length]}
                              />
                            ))}
                          </Pie>

                          <Tooltip
                            contentStyle={{
                              backgroundColor: "#101522",
                              border: "1px solid #37305a",
                              borderRadius: "10px",
                              color: "#e2e8f0",
                            }}
                          />

                          <Legend />
                        </PieChart>
                      )}
                    </ResponsiveContainer>
                  </div>
                </>
              )}
            </div>
          </div>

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

              <div className="flex flex-wrap items-center gap-2">
                {pagination && (
                  <span className="rounded-lg border border-violet-400/20 bg-violet-500/10 px-3 py-2 text-xs text-violet-300">
                    {pagination.total_rows} total records
                  </span>
                )}

                <button
                  onClick={exportCSV}
                  disabled={loading || results.length === 0 || columns.length === 0}
                  className="flex items-center gap-2 rounded-lg border border-emerald-400/20 bg-emerald-500/10 px-3 py-2 text-xs font-medium text-emerald-300 transition hover:bg-emerald-500/20 disabled:cursor-not-allowed disabled:opacity-40"
                  title="Download the currently displayed query results as CSV"
                >
                  <Download size={14} />
                  Export CSV
                </button>
              </div>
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