import { useEffect, useState } from 'react';
import client from '@/lib/client';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import {
  Accordion,
  AccordionContent,
  AccordionItem,
  AccordionTrigger,
} from '@/components/ui/accordion';
import { Loader2 } from 'lucide-react';

interface EndpointParam {
  name: string;
  type: string;
  required: boolean;
  description: string;
}

interface EndpointDoc {
  method: string;
  path: string;
  summary: string;
  description: string;
  parameters: EndpointParam[];
  request_body: Record<string, any> | null;
  response_schema: Record<string, any> | null;
}

interface ApiDocsData {
  title: string;
  version: string;
  description: string;
  endpoints: EndpointDoc[];
}

const methodColors: Record<string, string> = {
  GET: 'bg-green-100 text-green-800',
  POST: 'bg-blue-100 text-blue-800',
  PUT: 'bg-amber-100 text-amber-800',
  DELETE: 'bg-red-100 text-red-800',
};

const ApiDocs = () => {
  const [docs, setDocs] = useState<ApiDocsData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    fetchDocs();
  }, []);

  const fetchDocs = async () => {
    try {
      setLoading(true);
      const response = await client.apiCall.invoke({
        url: '/api/v1/inventory/api-docs',
        method: 'GET',
        data: {},
      });
      setDocs(response.data);
    } catch (err: any) {
      setError(err?.data?.detail || err?.message || 'Failed to load API docs');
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

  if (!docs) return null;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">{docs.title}</h1>
        <p className="text-slate-500 mt-1">{docs.description}</p>
        <Badge variant="secondary" className="mt-2">v{docs.version}</Badge>
      </div>

      {/* Architecture Info */}
      <Card className="border-slate-200 bg-slate-50">
        <CardContent className="p-4">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-sm">
            <div>
              <p className="font-semibold text-slate-700">Architecture</p>
              <p className="text-slate-500">Service Layer + Repository Pattern</p>
            </div>
            <div>
              <p className="font-semibold text-slate-700">Authentication</p>
              <p className="text-slate-500">OAuth2 / JWT Bearer Token</p>
            </div>
            <div>
              <p className="font-semibold text-slate-700">Database</p>
              <p className="text-slate-500">PostgreSQL with SQLAlchemy ORM</p>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Endpoints */}
      <Card className="border-slate-200">
        <CardHeader>
          <CardTitle className="text-lg">API Endpoints</CardTitle>
        </CardHeader>
        <CardContent>
          <Accordion type="multiple" className="space-y-2">
            {docs.endpoints.map((endpoint, idx) => (
              <AccordionItem key={idx} value={`endpoint-${idx}`} className="border border-slate-200 rounded-lg px-4">
                <AccordionTrigger className="hover:no-underline py-3">
                  <div className="flex items-center gap-3 text-left">
                    <Badge className={`${methodColors[endpoint.method]} font-mono text-xs px-2 py-0.5`}>
                      {endpoint.method}
                    </Badge>
                    <code className="text-sm text-slate-700 font-mono">{endpoint.path}</code>
                    <span className="text-sm text-slate-500 hidden md:inline">— {endpoint.summary}</span>
                  </div>
                </AccordionTrigger>
                <AccordionContent className="pb-4">
                  <div className="space-y-4 pt-2">
                    <p className="text-sm text-slate-600">{endpoint.description}</p>

                    {/* Parameters */}
                    {endpoint.parameters.length > 0 && (
                      <div>
                        <h4 className="text-sm font-semibold text-slate-700 mb-2">Parameters</h4>
                        <div className="bg-slate-50 rounded-lg overflow-hidden">
                          <table className="w-full text-sm">
                            <thead>
                              <tr className="border-b border-slate-200">
                                <th className="text-left p-2 font-medium text-slate-600">Name</th>
                                <th className="text-left p-2 font-medium text-slate-600">Type</th>
                                <th className="text-left p-2 font-medium text-slate-600">Required</th>
                                <th className="text-left p-2 font-medium text-slate-600">Description</th>
                              </tr>
                            </thead>
                            <tbody>
                              {endpoint.parameters.map((param, pIdx) => (
                                <tr key={pIdx} className="border-b border-slate-100 last:border-0">
                                  <td className="p-2 font-mono text-xs text-blue-700">{param.name}</td>
                                  <td className="p-2 text-slate-600">{param.type}</td>
                                  <td className="p-2">
                                    {param.required ? (
                                      <Badge variant="destructive" className="text-xs">Required</Badge>
                                    ) : (
                                      <span className="text-slate-400 text-xs">Optional</span>
                                    )}
                                  </td>
                                  <td className="p-2 text-slate-600">{param.description}</td>
                                </tr>
                              ))}
                            </tbody>
                          </table>
                        </div>
                      </div>
                    )}

                    {/* Request Body */}
                    {endpoint.request_body && (
                      <div>
                        <h4 className="text-sm font-semibold text-slate-700 mb-2">Request Body</h4>
                        <pre className="bg-slate-900 text-green-400 p-3 rounded-lg text-xs overflow-x-auto">
                          {JSON.stringify(endpoint.request_body, null, 2)}
                        </pre>
                      </div>
                    )}

                    {/* Response Schema */}
                    {endpoint.response_schema && (
                      <div>
                        <h4 className="text-sm font-semibold text-slate-700 mb-2">Response Schema</h4>
                        <pre className="bg-slate-900 text-blue-400 p-3 rounded-lg text-xs overflow-x-auto">
                          {JSON.stringify(endpoint.response_schema, null, 2)}
                        </pre>
                      </div>
                    )}
                  </div>
                </AccordionContent>
              </AccordionItem>
            ))}
          </Accordion>
        </CardContent>
      </Card>
    </div>
  );
};

export default ApiDocs;