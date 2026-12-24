import {
  AreaChart,
  Area,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
export default function Chart({
  calls,
}: {
  calls: { time: string; seconds: number }[];
}) {
  return (
    <ResponsiveContainer width="100%" height={200}>
      <AreaChart data={[...calls].reverse()}>
        <XAxis dataKey="time" hide />
        <YAxis width={36} />
        <Tooltip contentStyle={{ color: "#111" }} />
        <Area dataKey="seconds" stroke="#46b9aa" fill="#46b9aa44" dot />
      </AreaChart>
    </ResponsiveContainer>
  );
}
