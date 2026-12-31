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
  Scatter,
  ScatterChart,
  Tooltip,
  XAxis,
  YAxis,
  Area,
  AreaChart,
} from "recharts";
import { formatCompact } from "@/lib/format";

export const PALETTE = [
  "#3560f0",
  "#16a34a",
  "#f59e0b",
  "#ef4444",
  "#8b5cf6",
  "#06b6d4",
  "#ec4899",
  "#84cc16",
  "#f97316",
  "#64748b",
];

const axisProps = {
  tick: { fontSize: 11, fill: "#64748b" },
  tickLine: false,
  axisLine: { stroke: "#e2e8f0" },
};

function compact(v: number): string {
  return formatCompact(v);
}

export interface Point {
  name: string;
  value: number;
}

export function BarChartView({
  data,
  color = PALETTE[0],
  horizontal = false,
}: {
  data: Point[];
  color?: string;
  horizontal?: boolean;
}) {
  return (
    <ResponsiveContainer width="100%" height={320}>
      <BarChart data={data} layout={horizontal ? "vertical" : "horizontal"}>
        <CartesianGrid strokeDasharray="3 3" stroke="#eef2f7" vertical={!horizontal} horizontal={horizontal} />
        {horizontal ? (
          <>
            <XAxis type="number" tickFormatter={compact} {...axisProps} />
            <YAxis type="category" dataKey="name" width={120} {...axisProps} />
          </>
        ) : (
          <>
            <XAxis dataKey="name" {...axisProps} interval={0} angle={-30} textAnchor="end" height={70} />
            <YAxis tickFormatter={compact} {...axisProps} />
          </>
        )}
        <Tooltip formatter={(v: number) => formatCompact(v)} />
        <Bar dataKey="value" radius={[4, 4, 0, 0]}>
          {data.map((_, i) => (
            <Cell key={i} fill={color} />
          ))}
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  );
}

export function LineChartView({ data, color = PALETTE[0] }: { data: Point[]; color?: string }) {
  return (
    <ResponsiveContainer width="100%" height={320}>
      <LineChart data={data}>
        <CartesianGrid strokeDasharray="3 3" stroke="#eef2f7" />
        <XAxis dataKey="name" {...axisProps} minTickGap={20} />
        <YAxis tickFormatter={compact} {...axisProps} />
        <Tooltip formatter={(v: number) => formatCompact(v)} />
        <Line type="monotone" dataKey="value" stroke={color} strokeWidth={2} dot={false} />
      </LineChart>
    </ResponsiveContainer>
  );
}

export function AreaChartView({ data, color = PALETTE[5] }: { data: Point[]; color?: string }) {
  return (
    <ResponsiveContainer width="100%" height={320}>
      <AreaChart data={data}>
        <defs>
          <linearGradient id="areaFill" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor={color} stopOpacity={0.35} />
            <stop offset="100%" stopColor={color} stopOpacity={0.02} />
          </linearGradient>
        </defs>
        <CartesianGrid strokeDasharray="3 3" stroke="#eef2f7" />
        <XAxis dataKey="name" {...axisProps} minTickGap={20} />
        <YAxis tickFormatter={compact} {...axisProps} />
        <Tooltip formatter={(v: number) => formatCompact(v)} />
        <Area type="monotone" dataKey="value" stroke={color} strokeWidth={2} fill="url(#areaFill)" />
      </AreaChart>
    </ResponsiveContainer>
  );
}

export function DonutChartView({ data }: { data: Point[] }) {
  return (
    <ResponsiveContainer width="100%" height={320}>
      <PieChart>
        <Pie data={data} dataKey="value" nameKey="name" innerRadius={70} outerRadius={110} paddingAngle={2}>
          {data.map((_, i) => (
            <Cell key={i} fill={PALETTE[i % PALETTE.length]} />
          ))}
        </Pie>
        <Tooltip formatter={(v: number) => formatCompact(v)} />
        <Legend wrapperStyle={{ fontSize: 12 }} />
      </PieChart>
    </ResponsiveContainer>
  );
}

export function PieChartView({ data }: { data: Point[] }) {
  return (
    <ResponsiveContainer width="100%" height={320}>
      <PieChart>
        <Pie data={data} dataKey="value" nameKey="name" outerRadius={110}>
          {data.map((_, i) => (
            <Cell key={i} fill={PALETTE[i % PALETTE.length]} />
          ))}
        </Pie>
        <Tooltip formatter={(v: number) => formatCompact(v)} />
        <Legend wrapperStyle={{ fontSize: 12 }} />
      </PieChart>
    </ResponsiveContainer>
  );
}

export function ScatterChartView({ data }: { data: { x: number; y: number; name?: string }[] }) {
  return (
    <ResponsiveContainer width="100%" height={320}>
      <ScatterChart>
        <CartesianGrid strokeDasharray="3 3" stroke="#eef2f7" />
        <XAxis type="number" dataKey="x" name="x" tickFormatter={compact} {...axisProps} />
        <YAxis type="number" dataKey="y" name="y" tickFormatter={compact} {...axisProps} />
        <Tooltip formatter={(v: number) => formatCompact(v)} />
        <Scatter data={data} fill={PALETTE[4]} />
      </ScatterChart>
    </ResponsiveContainer>
  );
}
