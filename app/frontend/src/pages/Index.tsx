import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import client from '@/lib/client';
import { Loader2 } from 'lucide-react';
import { Button } from '@/components/ui/button';

const Index = () => {
  const navigate = useNavigate();
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    client.auth
      .me()
      .then((res) => {
        if (res?.data) {
          navigate('/dashboard');
        } else {
          setLoading(false);
        }
      })
      .catch(() => {
        setLoading(false);
      });
  }, []);

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-slate-900">
        <Loader2 className="h-8 w-8 animate-spin text-blue-500" />
      </div>
    );
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-slate-900 via-slate-800 to-slate-900">
      <div className="text-center space-y-8 p-8">
        <div className="space-y-4">
          <div className="flex items-center justify-center gap-3">
            <div className="w-12 h-12 bg-blue-600 rounded-lg flex items-center justify-center">
              <svg className="w-7 h-7 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M20 7l-8-4-8 4m16 0l-8 4m8-4v10l-8 4m0-10L4 7m8 4v10M4 7v10l8 4" />
              </svg>
            </div>
            <h1 className="text-4xl font-bold text-white">Inventory Manager</h1>
          </div>
          <p className="text-slate-400 text-lg max-w-md mx-auto">
            Professional inventory management system with real-time analytics, advanced search, and comprehensive API documentation.
          </p>
        </div>
        <Button
          onClick={() => client.auth.toLogin()}
          className="bg-blue-600 hover:bg-blue-700 text-white px-8 py-3 text-lg"
          size="lg"
        >
          Sign In to Continue
        </Button>
        <div className="grid grid-cols-3 gap-6 pt-8 max-w-lg mx-auto">
          <div className="text-center">
            <div className="text-2xl font-bold text-blue-400">CRUD</div>
            <div className="text-sm text-slate-500">Operations</div>
          </div>
          <div className="text-center">
            <div className="text-2xl font-bold text-green-400">REST</div>
            <div className="text-sm text-slate-500">API</div>
          </div>
          <div className="text-center">
            <div className="text-2xl font-bold text-purple-400">Real-time</div>
            <div className="text-sm text-slate-500">Analytics</div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default Index;