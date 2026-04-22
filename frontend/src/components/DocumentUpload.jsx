import React, { useState } from 'react';
import { useQueryClient } from '@tanstack/react-query';
import { useDropzone } from 'react-dropzone';
import { documentsApi } from '../services/api';
import { Upload, FileText, X, Loader, CheckCircle } from 'lucide-react';

export default function DocumentUpload() {
  const queryClient = useQueryClient();
  const [uploading, setUploading] = useState(false);
  const [progress, setProgress] = useState(0);
  const [uploadedFile, setUploadedFile] = useState(null);
  const [error, setError] = useState('');

  const onDrop = async (acceptedFiles) => {
    const file = acceptedFiles[0];
    if (!file) return;

    setError('');
    setUploading(true);
    setProgress(0);
    setUploadedFile(file);

    try {
      await documentsApi.upload(file, (percent) => setProgress(percent));
      queryClient.invalidateQueries(['documents']);
      
      setTimeout(() => {
        setUploading(false);
        setUploadedFile(null);
        setProgress(0);
      }, 2000);
    } catch (err) {
      setError(err.response?.data?.detail || 'Erro ao fazer upload');
      setUploading(false);
    }
  };

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: { 'application/pdf': ['.pdf'] },
    maxFiles: 1,
    disabled: uploading,
  });

  const handleCancel = () => {
    setUploading(false);
    setUploadedFile(null);
    setProgress(0);
    setError('');
  };

  return (
    <div className="bg-white rounded-xl p-8 shadow-sm border border-gray-200">
      {!uploading ? (
        <div
          {...getRootProps()}
          className={`border-2 border-dashed rounded-xl p-12 text-center cursor-pointer transition ${
            isDragActive
              ? 'border-blue-500 bg-blue-50'
              : 'border-gray-300 hover:border-blue-400 hover:bg-gray-50'
          }`}
        >
          <input {...getInputProps()} />
          <Upload className={`h-12 w-12 mx-auto mb-4 ${isDragActive ? 'text-blue-600' : 'text-gray-400'}`} />
          <p className="text-lg font-medium text-gray-900 mb-1">
            {isDragActive ? 'Solte o arquivo aqui' : 'Arraste um PDF ou clique para selecionar'}
          </p>
          <p className="text-sm text-gray-500">Apenas arquivos PDF · Máximo 20MB</p>
        </div>
      ) : (
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-3">
              <FileText className="h-8 w-8 text-blue-600" />
              <div>
                <p className="font-medium text-gray-900">{uploadedFile?.name}</p>
                <p className="text-sm text-gray-500">
                  {((uploadedFile?.size || 0) / 1048576).toFixed(2)} MB
                </p>
              </div>
            </div>
            {progress < 100 && (
              <button
                onClick={handleCancel}
                className="p-2 text-gray-400 hover:text-gray-600 hover:bg-gray-100 rounded-lg transition"
              >
                <X className="h-5 w-5" />
              </button>
            )}
          </div>

          <div className="space-y-2">
            <div className="flex items-center justify-between text-sm">
              <span className="text-gray-600">
                {progress < 100 ? 'Enviando...' : 'Processando documento...'}
              </span>
              <span className="font-medium text-blue-600">{progress}%</span>
            </div>
            <div className="w-full bg-gray-200 rounded-full h-2">
              <div
                className="bg-blue-600 h-2 rounded-full transition-all duration-300"
                style={{ width: `${progress}%` }}
              />
            </div>
          </div>

          {progress === 100 && (
            <div className="flex items-center space-x-2 text-green-600 text-sm">
              <CheckCircle className="h-4 w-4" />
              <span>Upload concluído! O documento será processado em breve.</span>
            </div>
          )}
        </div>
      )}

      {error && (
        <div className="mt-4 bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-lg text-sm">
          {error}
        </div>
      )}
    </div>
  );
}