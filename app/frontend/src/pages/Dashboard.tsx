import { useEffect, useState } from 'react';
import client from '@/lib/client';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import {
  Package,
  DollarSign,
  AlertTriangle,
  TrendingUp,
  Loader2,
  XCircle,
} from 'lucide-react';

interface CategoryBreakdown {
  category: string;
  count: number;
  total_value: number;
}

interface RecentActivity {
  id: number;
  action: string;
  details: string | null;
  product_id: number | null;
  created_at: string | null;
}

interface DashboardData {
  total_products: number;
  total_inventory_value: number;
  low_stock_count: number;
  out_of_stock_count: number;
  total_quantity: number;
  categories: CategoryBreakdown[];
  recent_activities: RecentActivity[];
}

const Dashboard = () => {
  const [data, setData] = useState<DashboardData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    fetchDashboard();
  }, []);

  const fetchDashboard = async () => {
    try {
      setLoading(true);
      const response = await client.apiCall.invoke({
        url: '/api/v1/inventory/dashboard',
        method: 'GET',
        data: {},
      });
      setData(response.data);
    } catch (err: any) {
      setError(err?.data?.detail || err?.message || 'Failed to load dashboard');
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <Loader2 className="h-8 w-8 animate-spin text-blue-600" />
      </div>
    );
  }

  if (error) {
    return (
      <div className="text-center py-12">
        <p className="text-red-500">{error}</p>
      </div>
    );
  }

  if (!data) return null;

  const stats = [
    {
      title: 'Total Products',
      value: data.total_products,
      icon: Package,
      color: 'text-blue-600',
      bg: 'bg-blue-50',
    },
    {
      title: 'Inventory Value',
      value: `$${data.total_inventory_value.toLocaleString()}`,
      icon: DollarSign,
      color: 'text-green-600',
      bg: 'bg-green-50',
    },
    {
      title: 'Low Stock Alerts',
      value: data.low_stock_count,
      icon: AlertTriangle,
      color: 'text-amber-600',
      bg: 'bg-amber-50',
    },
    {
      title: 'Out of Stock',
      value: data.out_of_stock_count,
      icon: XCircle,
      color: 'text-red-600',
      bg: 'bg-red-50',
    },
    {
      title: 'Total Quantity',
      value: data.total_quantity.toLocaleString(),
      icon: TrendingUp,
      color: 'text-purple-600',
      bg: 'bg-purple-50',
    },
  ];

  const actionColors: Record<string, string> = {
    created: 'bg-green-100 text-green-800',
    updated: 'bg-blue-100 text-blue-800',
    deleted: 'bg-red-100 text-red-800',
    stock_adjusted: 'bg-amber-100 text-amber-800',
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Dashboard</h1>
        <p className="text-slate-500 mt-1">Overview of your inventory system</p>
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-4">
        {stats.map((stat) => (
          <Card key={stat.title} className="border-slate-200">
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className={`p-2.5 rounded-lg ${stat.bg}`}>
                  <stat.icon className={`w-5 h-5 ${stat.color}`} />
                </div>
                <div>
                  <p className="text-xs text-slate-500 font-medium">{stat.title}</p>
                  <p className="text-xl font-bold text-slate-900">{stat.value}</p>
                </div>
              </div>
            </CardContent>
          </Card>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Category Breakdown */}
        <Card className="border-slate-200">
          <CardHeader className="pb-3">
            <CardTitle className="text-lg">Category Breakdown</CardTitle>
          </CardHeader>
          <CardContent>
            {data.categories.length === 0 ? (
              <p className="text-slate-500 text-sm">No categories yet. Add products to see breakdown.</p>
            ) : (
              <div className="space-y-3">
                {data.categories.map((cat) => (
                  <div key={cat.category} className="flex items-center justify-between py-2 border-b border-slate-100 last:border-0">
                    <div>
                      <p className="font-medium text-slate-900">{cat.category}</p>
                      <p className="text-xs text-slate-500">{cat.count} products</p>
                    </div>
                    <span className="font-semibold text-slate-700">
                      ${cat.total_value.toLocaleString()}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>

        {/* Recent Activity */}
        <Card className="border-slate-200">
          <CardHeader className="pb-3">
            <CardTitle className="text-lg">Recent Activity</CardTitle>
          </CardHeader>
          <CardContent>
            {data.recent_activities.length === 0 ? (
              <p className="text-slate-500 text-sm">No recent activity. Actions will appear here.</p>
            ) : (
              <div className="space-y-3">
                {data.recent_activities.map((activity) => (
                  <div key={activity.id} className="flex items-start gap-3 py-2 border-b border-slate-100 last:border-0">
                    <Badge className={actionColors[activity.action] || 'bg-slate-100 text-slate-800'} variant="secondary">
                      {activity.action}
                    </Badge>
                    <div className="flex-1 min-w-0">
                      <p className="text-sm text-slate-700 truncate">{activity.details || 'No details'}</p>
                      {activity.created_at && (
                        <p className="text-xs text-slate-400 mt-0.5">
                          {new Date(activity.created_at).toLocaleString()}
                        </p>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
};

export default Dashboard;