import React from 'react';
import { useNavigate } from 'react-router-dom';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { documentsApi } from '../services/api';
import DocumentUpload from '../components/DocumentUpload';
import { FileText, LogOut, Trash2, Clock, CheckCircle, AlertCircle, Loader } from 'lucide-react';

const STATUS_CONFIG = {
  pending: { icon: Clock, text: 'Processando...', color: 'text-yellow-600 bg-yellow-50' },
  processing: { icon: Loader, text: 'Processando...', color: 'text-blue-600 bg-blue-50' },
  ready: { icon: CheckCircle, text: 'Pronto', color: 'text-green-600 bg-green-50' },
  error: { icon: AlertCircle, text: 'Erro', color: 'text-red-600 bg-red-50' },
};

export default function Dashboard() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();

  const { data: documents, isLoading } = useQuery({
    queryKey: ['documents'],
    queryFn: async () => {
      const res = await documentsApi.list();
      return Array.isArray(res.data) ? res.data : [];
    },
    refetchInterval: (query) => {
      const data = query?.state?.data;
      if (!Array.isArray(data)) return false;
      const hasProcessing = data.some((doc) => ['pending', 'processing'].includes(doc.status));
      return hasProcessing ? 3000 : false;
    },
  });

  const deleteMutation = useMutation({
    mutationFn: documentsApi.delete,
    onSuccess: () => {
      queryClient.invalidateQueries(['documents']);
    },
  });

  const handleLogout = () => {
    localStorage.removeItem('token');
    navigate('/login');
  };

  const formatFileSize = (bytes) => {
    if (bytes < 1024) return bytes + ' B';
    if (bytes < 1048576) return (bytes / 1024).toFixed(1) + ' KB';
    return (bytes / 1048576).toFixed(1) + ' MB';
  };

  const formatDate = (dateString) => {
    return new Date(dateString).toLocaleDateString('pt-BR', {
      day: '2-digit',
      month: '2-digit',
      year: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    });
  };

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white shadow-sm border-b">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4 flex items-center justify-between">
          <div className="flex items-center space-x-3">
            <div className="h-10 w-10 bg-blue-600 rounded-lg flex items-center justify-center">
              <FileText className="h-6 w-6 text-white" />
            </div>
            <div>
              <h1 className="text-2xl font-bold text-gray-900">DocuMind</h1>
              <p className="text-sm text-gray-500">Meus Documentos</p>
            </div>
          </div>
          <button
            onClick={handleLogout}
            className="flex items-center space-x-2 px-4 py-2 text-sm text-gray-700 hover:text-gray-900 hover:bg-gray-100 rounded-lg transition"
          >
            <LogOut className="h-4 w-4" />
            <span>Sair</span>
          </button>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Upload Section */}
        <DocumentUpload />

        {/* Documents List */}
        <div className="mt-8">
          <h2 className="text-lg font-semibold text-gray-900 mb-4">
            Documentos Recentes
          </h2>

          {isLoading ? (
            <div className="bg-white rounded-xl p-12 text-center">
              <Loader className="h-8 w-8 animate-spin text-blue-600 mx-auto mb-2" />
              <p className="text-gray-500">Carregando documentos...</p>
            </div>
          ) : !documents || documents.length === 0 ? (
            <div className="bg-white rounded-xl p-12 text-center">
              <FileText className="h-12 w-12 text-gray-300 mx-auto mb-3" />
              <p className="text-gray-500">Nenhum documento enviado ainda</p>
            </div>
          ) : (
            <div className="grid gap-4">
              {documents.map((doc) => {
                const statusConfig = STATUS_CONFIG[doc.status];
                const StatusIcon = statusConfig.icon;
                const canOpen = doc.status === 'ready';

                return (
                  <div
                    key={doc.id}
                    className="bg-white rounded-xl p-6 shadow-sm border border-gray-200 hover:shadow-md transition"
                  >
                    <div className="flex items-start justify-between">
                      <div
                        className={`flex-1 ${canOpen ? 'cursor-pointer' : 'cursor-default'}`}
                        onClick={() => canOpen && navigate(`/document/${doc.id}`)}
                      >
                        <div className="flex items-center space-x-3 mb-2">
                          <FileText className="h-5 w-5 text-blue-600" />
                          <h3 className="font-medium text-gray-900 truncate">
                            {doc.original_filename}
                          </h3>
                        </div>

                        <div className="flex items-center space-x-4 text-sm text-gray-500">
                          <span>{formatFileSize(doc.file_size)}</span>
                          {doc.page_count && <span>{doc.page_count} páginas</span>}
                          {doc.chunk_count && <span>{doc.chunk_count} chunks</span>}
                          <span>{formatDate(doc.created_at)}</span>
                        </div>
                      </div>

                      <div className="flex items-center space-x-3 ml-4">
                        <span
                          className={`inline-flex items-center space-x-1.5 px-3 py-1.5 rounded-lg text-xs font-medium ${statusConfig.color}`}
                        >
                          <StatusIcon className="h-3.5 w-3.5" />
                          <span>{statusConfig.text}</span>
                        </span>

                        <button
                          onClick={() => deleteMutation.mutate(doc.id)}
                          disabled={deleteMutation.isLoading}
                          className="p-2 text-gray-400 hover:text-red-600 hover:bg-red-50 rounded-lg transition disabled:opacity-50"
                          title="Excluir documento"
                        >
                          <Trash2 className="h-4 w-4" />
                        </button>
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      </main>
    </div>
  );
}