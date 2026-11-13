import React from 'react';
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  BarChart,
  Bar,
  LineChart,
  Line,
  PieChart,
  Pie,
  Cell,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend
} from 'recharts';

// Custom theme color mappings
const COLORS = ['#385eff', '#10B981', '#F59E0B', '#EF4444', '#8B5CF6'];

interface ChartDataProps {
  data: any[];
}

export const RevenueTrendChart: React.FC<ChartDataProps> = ({ data }) => {
  return (
    <div className="h-72 w-full text-xs">
      <ResponsiveContainer width="100%" height="100%">
        <AreaChart data={data} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
          <defs>
            <linearGradient id="colorRevenue" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor="#385eff" stopOpacity={0.2}/>
              <stop offset="95%" stopColor="#385eff" stopOpacity={0}/>
            </linearGradient>
            <linearGradient id="colorProfit" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor="#10B981" stopOpacity={0.2}/>
              <stop offset="95%" stopColor="#10B981" stopOpacity={0}/>
            </linearGradient>
          </defs>
          <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#E2E8F0" className="dark:stroke-slate-800" />
          <XAxis dataKey="month" stroke="#94A3B8" />
          <YAxis stroke="#94A3B8" />
          <Tooltip 
            contentStyle={{ backgroundColor: '#1E293B', border: 'none', borderRadius: '8px', color: '#F8FAFC' }}
            formatter={(value: any) => [`$${value.toLocaleString()}`, undefined]}
          />
          <Legend wrapperStyle={{ paddingTop: '10px' }} />
          <Area type="monotone" dataKey="revenue" name="Revenue" stroke="#385eff" strokeWidth={2} fillOpacity={1} fill="url(#colorRevenue)" />
          <Area type="monotone" dataKey="profit" name="Gross Profit" stroke="#10B981" strokeWidth={2} fillOpacity={1} fill="url(#colorProfit)" />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
};

export const SalesByRegionChart: React.FC<ChartDataProps> = ({ data }) => {
  return (
    <div className="h-72 w-full text-xs">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#E2E8F0" className="dark:stroke-slate-800" />
          <XAxis dataKey="region" stroke="#94A3B8" />
          <YAxis stroke="#94A3B8" />
          <Tooltip 
            contentStyle={{ backgroundColor: '#1E293B', border: 'none', borderRadius: '8px', color: '#F8FAFC' }}
            formatter={(value: any) => [`$${value.toLocaleString()}`, 'Sales']}
          />
          <Bar dataKey="sales" name="Sales ($)" radius={[4, 4, 0, 0]}>
            {data.map((_, index) => (
              <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
};

export const ProductPerformanceChart: React.FC<ChartDataProps> = ({ data }) => {
  return (
    <div className="h-72 w-full text-xs">
      <ResponsiveContainer width="100%" height="100%">
        <PieChart>
          <Pie
            data={data}
            cx="50%"
            cy="45%"
            innerRadius={60}
            outerRadius={80}
            paddingAngle={5}
            dataKey="value"
            nameKey="category"
          >
            {data.map((_, index) => (
              <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
            ))}
          </Pie>
          <Tooltip 
            contentStyle={{ backgroundColor: '#1E293B', border: 'none', borderRadius: '8px', color: '#F8FAFC' }}
            formatter={(value: any) => [`$${value.toLocaleString()}`, undefined]}
          />
          <Legend verticalAlign="bottom" height={36} wrapperStyle={{ bottom: 0 }} />
        </PieChart>
      </ResponsiveContainer>
    </div>
  );
};

export const CustomerGrowthChart: React.FC<ChartDataProps> = ({ data }) => {
  return (
    <div className="h-72 w-full text-xs">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={data} margin={{ top: 10, right: 15, left: -20, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#E2E8F0" className="dark:stroke-slate-800" />
          <XAxis dataKey="month" stroke="#94A3B8" />
          <YAxis stroke="#94A3B8" />
          <Tooltip 
            contentStyle={{ backgroundColor: '#1E293B', border: 'none', borderRadius: '8px', color: '#F8FAFC' }}
            formatter={(value: any) => [value.toLocaleString(), undefined]}
          />
          <Legend wrapperStyle={{ paddingTop: '10px' }} />
          <Line type="monotone" dataKey="total" name="Total Customers" stroke="#385eff" strokeWidth={3} dot={{ r: 4 }} activeDot={{ r: 6 }} />
          <Line type="monotone" dataKey="new_users" name="New Signups" stroke="#10B981" strokeWidth={2} strokeDasharray="5 5" />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
};

export const ForecastIntervalChart: React.FC<{ data: any[], metricLabel: string }> = ({ data, metricLabel }) => {
  return (
    <div className="h-80 w-full text-xs">
      <ResponsiveContainer width="100%" height="100%">
        <AreaChart data={data} margin={{ top: 10, right: 15, left: -10, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#E2E8F0" className="dark:stroke-slate-800" />
          <XAxis dataKey="date" stroke="#94A3B8" />
          <YAxis stroke="#94A3B8" />
          <Tooltip
            contentStyle={{ backgroundColor: '#1E293B', border: 'none', borderRadius: '8px', color: '#F8FAFC' }}
            formatter={(value: any, name: any) => {
              if (Array.isArray(value)) {
                return [`${Number(value[0]).toLocaleString()} – ${Number(value[1]).toLocaleString()}`, name];
              }
              return [Number(value).toLocaleString(), name];
            }}
          />
          <Legend wrapperStyle={{ paddingTop: '10px' }} />
          {/* 95% Prediction Interval Band */}
          <Area
            type="monotone"
            dataKey="ci_95"
            stroke="none"
            fill="#6366f1"
            fillOpacity={0.12}
            name="95% Confidence Band"
          />
          {/* 80% Prediction Interval Band */}
          <Area
            type="monotone"
            dataKey="ci_80"
            stroke="none"
            fill="#385eff"
            fillOpacity={0.24}
            name="80% Confidence Band"
          />
          {/* Predicted / Historical line value */}
          <Line
            type="monotone"
            dataKey="value"
            name={`Expected ${metricLabel}`}
            stroke="#385eff"
            strokeWidth={3}
            dot={{ r: 3 }}
          />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
};
