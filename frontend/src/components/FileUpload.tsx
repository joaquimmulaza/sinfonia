import React, { useState, useCallback } from 'react';
import { useDropzone } from 'react-dropzone'; // Need to install this or just use native
import { Upload, FileAudio, CheckCircle, AlertCircle, Loader2 } from 'lucide-react';
import { Card, CardContent } from '@/components/ui/card';
import { Progress } from '@/components/ui/progress';
import { cn } from '@/lib/utils';

interface FileUploadProps {
    onFileSelect: (file: File) => void;
    isUploading: boolean;
    progress: number;
}

export function FileUpload({ onFileSelect, isUploading, progress }: FileUploadProps) {
    const [dragActive, setDragActive] = useState(false);
    const [selectedFile, setSelectedFile] = useState<File | null>(null);

    const handleDrag = useCallback((e: React.DragEvent) => {
        e.preventDefault();
        e.stopPropagation();
        if (e.type === "dragenter" || e.type === "dragover") {
            setDragActive(true);
        } else if (e.type === "dragleave") {
            setDragActive(false);
        }
    }, []);

    const handleDrop = useCallback((e: React.DragEvent) => {
        e.preventDefault();
        e.stopPropagation();
        setDragActive(false);
        if (e.dataTransfer.files && e.dataTransfer.files[0]) {
            const file = e.dataTransfer.files[0];
            if (file.type.startsWith('audio/')) {
                setSelectedFile(file);
                onFileSelect(file);
            } else {
                alert("Please upload an audio file.");
            }
        }
    }, [onFileSelect]);

    const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
        e.preventDefault();
        if (e.target.files && e.target.files[0]) {
            const file = e.target.files[0];
            setSelectedFile(file);
            onFileSelect(file);
        }
    };

    return (
        <Card className={cn(
            "w-full max-w-xl mx-auto transition-all duration-300 border-2 border-dashed",
            dragActive ? "border-primary bg-primary/5 scale-105" : "border-muted-foreground/25",
            isUploading ? "border-none" : ""
        )}>
            <CardContent className="flex flex-col items-center justify-center p-10 space-y-6 text-center min-h-[300px]">
                {isUploading ? (
                    <div className="w-full space-y-6 animate-in fade-in zoom-in duration-500">
                        <div className="relative w-24 h-24 mx-auto">
                            {/* Pulse Animation */}
                            <div className="absolute inset-0 rounded-full bg-primary/20 animate-ping"></div>
                            <div className="relative flex items-center justify-center w-full h-full bg-background rounded-full border-4 border-primary shadow-xl">
                                <Loader2 className="w-10 h-10 text-primary animate-spin" />
                            </div>
                        </div>
                        <div className="space-y-2">
                            <h3 className="text-xl font-semibold tracking-tight">Processing Audio...</h3>
                            <p className="text-sm text-muted-foreground">Transcribing and censoring explicit content</p>
                        </div>
                        <div className="w-full max-w-xs mx-auto space-y-1">
                            <Progress value={progress} className="h-2" />
                            <p className="text-xs text-muted-foreground text-right">{Math.round(progress)}%</p>
                        </div>
                    </div>
                ) : (
                    <>
                        <div className="p-4 rounded-full bg-secondary/50 ring-1 ring-border shadow-sm">
                            <Upload className="w-10 h-10 text-muted-foreground" />
                        </div>
                        <div className="space-y-2">
                            <h3 className="text-xl font-semibold tracking-tight">Upload your song</h3>
                            <p className="text-sm text-muted-foreground max-w-xs mx-auto">
                                Drag and drop your audio file here, or click to browse.
                                <br />
                                <span className="text-xs opacity-75">Supports MP3, WAV, OGG</span>
                            </p>
                        </div>

                        <input
                            type="file"
                            id="file-upload"
                            className="hidden"
                            accept="audio/*"
                            onChange={handleChange}
                        />
                        <label
                            htmlFor="file-upload"
                            className="inline-flex items-center justify-center px-8 py-3 text-sm font-medium transition-colors rounded-full shadow-lg cursor-pointer bg-primary text-primary-foreground hover:bg-primary/90 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring disabled:pointer-events-none disabled:opacity-50"
                        >
                            Select File
                        </label>

                        {/* Drag overlay */}
                        <div
                            className="absolute inset-0 z-10"
                            onDragEnter={handleDrag}
                            onDragLeave={handleDrag}
                            onDragOver={handleDrag}
                            onDrop={handleDrop}
                        />
                    </>
                )}
            </CardContent>
        </Card>
    );
}
