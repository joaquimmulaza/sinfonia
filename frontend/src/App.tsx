import { useState } from 'react'
import { FileUpload } from '@/components/FileUpload'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card'
import { Download, Music, RefreshCw } from 'lucide-react'

function App() {
    const [isUploading, setIsUploading] = useState(false)
    const [progress, setProgress] = useState(0)
    const [processedFileUrl, setProcessedFileUrl] = useState<string | null>(null)
    const [originalFileName, setOriginalFileName] = useState<string>("")

    const handleFileSelect = async (file: File) => {
        setIsUploading(true)
        setProgress(0)
        setOriginalFileName(file.name)
        setProcessedFileUrl(null)

        const formData = new FormData()
        formData.append('file', file)

        try {
            // Simulate progress for better UX since we don't have real websocket progress yet
            const progressInterval = setInterval(() => {
                setProgress(prev => {
                    if (prev >= 90) return 90;
                    return prev + 5;
                })
            }, 500);

            const response = await fetch('http://localhost:8000/upload', {
                method: 'POST',
                body: formData,
            })

            clearInterval(progressInterval);
            setProgress(100);

            if (!response.ok) {
                throw new Error('Upload failed')
            }

            const blob = await response.blob()
            const url = window.URL.createObjectURL(blob)
            setProcessedFileUrl(url)
        } catch (error) {
            console.error('Error uploading file:', error)
            alert('Failed to process audio. Please try again.')
        } finally {
            setIsUploading(false)
        }
    }

    const handleReset = () => {
        setProcessedFileUrl(null)
        setProgress(0)
        setOriginalFileName("")
    }

    return (
        <div className="min-h-screen bg-gradient-to-b from-background to-secondary/20 p-8 flex flex-col items-center justify-center font-sans">
            <div className="w-full max-w-4xl space-y-12">

                <div className="text-center space-y-4">
                    <h1 className="text-5xl font-extrabold tracking-tight lg:text-6xl bg-clip-text text-transparent bg-gradient-to-r from-primary to-blue-600">
                        Sinfonia AI
                    </h1>
                    <p className="text-xl text-muted-foreground max-w-2xl mx-auto">
                        Automatically remove explicit content from your Portuguese songs using advanced AI.
                    </p>
                </div>

                {!processedFileUrl ? (
                    <FileUpload
                        onFileSelect={handleFileSelect}
                        isUploading={isUploading}
                        progress={progress}
                    />
                ) : (
                    <Card className="w-full max-w-xl mx-auto overflow-hidden border-2 border-primary/20 shadow-2xl animate-in fade-in slide-in-from-bottom-8 duration-700">
                        <CardHeader className="bg-secondary/30 border-b border-border/50">
                            <CardTitle className="flex items-center gap-2">
                                <Music className="w-6 h-6 text-primary" />
                                Processed Audio
                            </CardTitle>
                            <CardDescription>
                                {originalFileName} (Censored)
                            </CardDescription>
                        </CardHeader>
                        <CardContent className="p-8 space-y-8">
                            <div className="flex flex-col items-center justify-center space-y-6">
                                <div className="w-full bg-secondary/50 rounded-full p-4 ring-1 ring-border">
                                    <audio controls className="w-full focus:outline-none" src={processedFileUrl} autoPlay />
                                </div>

                                <div className="flex gap-4 w-full">
                                    <Button className="flex-1 gap-2 h-12 text-lg" onClick={() => {
                                        const a = document.createElement('a');
                                        a.href = processedFileUrl;
                                        a.download = `censored_${originalFileName}`;
                                        document.body.appendChild(a);
                                        a.click();
                                        document.body.removeChild(a);
                                    }}>
                                        <Download className="w-5 h-5" />
                                        Download
                                    </Button>
                                    <Button variant="outline" className="gap-2 h-12 text-lg" onClick={handleReset}>
                                        <RefreshCw className="w-5 h-5" />
                                        New Upload
                                    </Button>
                                </div>
                            </div>
                        </CardContent>
                    </Card>
                )}
            </div>
        </div>
    )
}

export default App
