import { useState, useRef } from "react";
import { Layout } from "@/components/layout";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { useImportProducts, useConfirmImport } from "@workspace/api-client-react";
import type { ImportedProductRow } from "@workspace/api-client-react/src/generated/api.schemas";
import { UploadCloud, FileSpreadsheet, AlertCircle, CheckCircle2, ArrowRight, X, Image as ImageIcon, Table as TableIcon } from "lucide-react";
import { useToast } from "@/hooks/use-toast";
import { useLocation } from "wouter";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Progress } from "@/components/ui/progress";
import { Input } from "@/components/ui/input";

type Step = 1 | 2 | 3;

export default function ImportWizard() {
  const [step, setStep] = useState<Step>(1);
  const [file, setFile] = useState<File | null>(null);
  const [rows, setRows] = useState<ImportedProductRow[]>([]);
  const [importErrors, setImportErrors] = useState<string[]>([]);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [isDragging, setIsDragging] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);
  
  const { toast } = useToast();
  const [, setLocation] = useLocation();

  const importProducts = useImportProducts();
  const confirmImport = useConfirmImport();

  const handleFileDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(false);
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      const droppedFile = e.dataTransfer.files[0];
      if (droppedFile.name.endsWith('.xlsx') || droppedFile.name.endsWith('.xls')) {
        setFile(droppedFile);
      } else {
        toast({ title: "Invalid file", description: "Please upload an Excel file (.xlsx or .xls)", variant: "destructive" });
      }
    }
  };

  const handleProcessFile = () => {
    if (!file) return;
    
    setUploadProgress(10);
    const interval = setInterval(() => {
      setUploadProgress(prev => Math.min(prev + 10, 90));
    }, 100);

    importProducts.mutate({ data: { file } }, {
      onSuccess: (result) => {
        clearInterval(interval);
        setUploadProgress(100);
        setTimeout(() => {
          setRows(result.rows);
          if (result.errors?.length) {
            setImportErrors(result.errors);
            toast({ 
              title: "Import completed with warnings", 
              description: `Found ${result.errors.length} issues during parsing.`,
              variant: "destructive"
            });
          } else {
            setImportErrors([]);
          }
          setStep(2);
        }, 500);
      },
      onError: () => {
        clearInterval(interval);
        setUploadProgress(0);
        toast({ title: "Failed to process file", description: "Please check the file format and try again.", variant: "destructive" });
      }
    });
  };

  const handleConfirm = () => {
    confirmImport.mutate({ data: { rows } }, {
      onSuccess: (result) => {
        toast({
          title: "Import Successful",
          description: `Successfully imported ${result.saved} of ${result.total} products.`,
        });
        setStep(3);
      },
      onError: () => {
        toast({ title: "Failed to save products", description: "An error occurred during save.", variant: "destructive" });
      }
    });
  };

  const handleRowChange = (index: number, field: keyof ImportedProductRow, value: any) => {
    const newRows = [...rows];
    newRows[index] = { ...newRows[index], [field]: value };
    setRows(newRows);
  };

  return (
    <Layout>
      <div className="max-w-5xl mx-auto flex flex-col gap-8 h-full">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Import Products</h1>
          <p className="text-muted-foreground mt-1">Upload an Excel file to bulk import products and images.</p>
        </div>

        <div className="flex items-center gap-4 py-4">
          {[
            { num: 1, label: "Upload File" },
            { num: 2, label: "Preview Data" },
            { num: 3, label: "Complete" },
          ].map((s) => (
            <div key={s.num} className="flex items-center gap-4 flex-1 last:flex-none">
              <div className={`flex items-center justify-center w-8 h-8 rounded-full border-2 font-medium transition-colors duration-300 ${
                step > s.num ? "bg-primary border-primary text-primary-foreground" : 
                step === s.num ? "border-primary text-primary bg-primary/10" : "border-muted text-muted-foreground"
              }`}>
                {step > s.num ? <CheckCircle2 className="w-5 h-5" /> : s.num}
              </div>
              <span className={`text-sm font-medium transition-colors duration-300 ${step >= s.num ? "text-foreground" : "text-muted-foreground"}`}>
                {s.label}
              </span>
              {s.num !== 3 && <div className="h-px bg-border flex-1 ml-4" />}
            </div>
          ))}
        </div>

        {step === 1 && (
          <div className="space-y-6 animate-in fade-in slide-in-from-bottom-4 duration-500">
            <div className="grid md:grid-cols-3 gap-6">
              <div className="md:col-span-2 space-y-6">
                <Card 
                  className={`border-dashed border-2 transition-all duration-200 ${isDragging ? "border-primary bg-primary/5 scale-[1.02]" : "border-border hover:border-primary/50"}`}
                  onDragOver={(e) => { e.preventDefault(); setIsDragging(true); }}
                  onDragLeave={() => setIsDragging(false)}
                  onDrop={handleFileDrop}
                >
                  <CardContent className="p-12">
                    <div className="flex flex-col items-center justify-center gap-4 text-center">
                      <div className={`w-16 h-16 rounded-full flex items-center justify-center transition-colors duration-300 ${isDragging ? "bg-primary text-primary-foreground" : "bg-primary/10 text-primary"}`}>
                        <UploadCloud className="w-8 h-8" />
                      </div>
                      <div>
                        <p className="text-lg font-medium">Drag & drop your Excel file here</p>
                        <p className="text-sm text-muted-foreground mt-1">Supports .xlsx and .xls up to 50MB</p>
                      </div>
                      <input 
                        type="file" 
                        accept=".xlsx, .xls" 
                        className="hidden" 
                        ref={fileInputRef}
                        onChange={(e) => {
                          if (e.target.files && e.target.files[0]) {
                            setFile(e.target.files[0]);
                          }
                        }}
                      />
                      <div className="flex items-center gap-2 mt-4">
                        <Button variant="outline" onClick={() => fileInputRef.current?.click()}>
                          Browse Files
                        </Button>
                      </div>
                    </div>
                  </CardContent>
                </Card>

                {file && (
                  <Card className="bg-muted/30 border-primary/20 shadow-sm animate-in fade-in zoom-in-95">
                    <CardContent className="p-4 flex items-center justify-between">
                      <div className="flex items-center gap-3">
                        <FileSpreadsheet className="w-8 h-8 text-green-600" />
                        <div>
                          <p className="font-medium text-sm">{file.name}</p>
                          <p className="text-xs text-muted-foreground">{(file.size / 1024 / 1024).toFixed(2)} MB</p>
                        </div>
                      </div>
                      <Button variant="ghost" size="icon" onClick={() => setFile(null)}>
                        <X className="w-4 h-4" />
                      </Button>
                    </CardContent>
                    {uploadProgress > 0 && uploadProgress < 100 && (
                      <div className="px-4 pb-4">
                        <Progress value={uploadProgress} className="h-2" />
                      </div>
                    )}
                  </Card>
                )}
              </div>

              <div className="space-y-4">
                <Card className="bg-muted/30">
                  <CardContent className="p-5">
                    <div className="flex items-center gap-2 mb-3">
                      <TableIcon className="w-5 h-5 text-muted-foreground" />
                      <h3 className="font-medium">Expected Format</h3>
                    </div>
                    <p className="text-sm text-muted-foreground mb-4">
                      The importer extracts images embedded directly in Excel cells. First row is assumed to be headers.
                    </p>
                    <div className="text-xs border rounded bg-card overflow-hidden">
                      <table className="w-full">
                        <thead className="bg-muted/50 border-b">
                          <tr>
                            <th className="p-2 text-left font-medium">Image</th>
                            <th className="p-2 text-left font-medium">Name</th>
                            <th className="p-2 text-left font-medium">Price</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y">
                          <tr>
                            <td className="p-2 text-muted-foreground">[Embedded]</td>
                            <td className="p-2">Widget A</td>
                            <td className="p-2">19.99</td>
                          </tr>
                          <tr>
                            <td className="p-2 text-muted-foreground">[Embedded]</td>
                            <td className="p-2">Widget B</td>
                            <td className="p-2">24.50</td>
                          </tr>
                        </tbody>
                      </table>
                    </div>
                    <div className="mt-4 pt-4 border-t text-xs text-muted-foreground">
                      Other supported columns: SKU, Description, Quantity, Category.
                    </div>
                  </CardContent>
                </Card>
              </div>
            </div>

            <div className="flex justify-end pt-4">
              <Button 
                onClick={handleProcessFile} 
                disabled={!file || importProducts.isPending}
                className="w-full sm:w-auto"
              >
                {importProducts.isPending ? "Parsing File..." : "Parse & Preview"}
                <ArrowRight className="w-4 h-4 ml-2" />
              </Button>
            </div>
          </div>
        )}

        {step === 2 && (
          <div className="space-y-6 animate-in fade-in slide-in-from-right-8 duration-500">
            {importErrors.length > 0 && (
              <Alert variant="destructive">
                <AlertCircle className="h-4 w-4" />
                <AlertTitle>Import Warnings</AlertTitle>
                <AlertDescription>
                  <ul className="list-disc pl-5 mt-2 space-y-1">
                    {importErrors.map((err, i) => (
                      <li key={i} className="text-sm">{err}</li>
                    ))}
                  </ul>
                </AlertDescription>
              </Alert>
            )}

            <div className="flex items-center justify-between">
              <h3 className="font-semibold text-lg">Preview Data ({rows.length} rows)</h3>
              <p className="text-sm text-muted-foreground">You can edit the values directly in the table before confirming.</p>
            </div>

            <div className="border rounded-lg bg-card overflow-hidden shadow-sm">
              <div className="overflow-x-auto max-h-[500px]">
                <table className="w-full text-sm text-left relative">
                  <thead className="text-xs text-muted-foreground bg-muted/80 uppercase sticky top-0 z-10 shadow-sm">
                    <tr>
                      <th className="px-4 py-3 font-medium w-16">Row</th>
                      <th className="px-4 py-3 font-medium w-16">Image</th>
                      <th className="px-4 py-3 font-medium min-w-[200px]">Name*</th>
                      <th className="px-4 py-3 font-medium">SKU</th>
                      <th className="px-4 py-3 font-medium w-28">Price*</th>
                      <th className="px-4 py-3 font-medium w-24">Qty</th>
                      <th className="px-4 py-3 font-medium">Category</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y">
                    {rows.map((row, idx) => {
                      const isNameInvalid = !row.name || row.name.trim() === "";
                      const isPriceInvalid = row.price === undefined || row.price === null || isNaN(Number(row.price)) || Number(row.price) < 0;
                      const hasError = isNameInvalid || isPriceInvalid;

                      return (
                        <tr key={idx} className={`hover:bg-muted/30 transition-colors ${hasError ? "bg-destructive/5" : ""}`}>
                          <td className="px-4 py-3 text-muted-foreground text-xs">{row.rowIndex}</td>
                          <td className="px-4 py-3">
                            {row.imageDataUrl ? (
                              <img src={row.imageDataUrl} className="w-10 h-10 object-contain rounded border bg-white shadow-sm" alt="Preview" />
                            ) : (
                              <div className="w-10 h-10 rounded border bg-muted/50 flex items-center justify-center">
                                <ImageIcon className="w-4 h-4 text-muted-foreground/30" />
                              </div>
                            )}
                          </td>
                          <td className="px-4 py-3">
                            <Input 
                              value={row.name || ""} 
                              onChange={(e) => handleRowChange(idx, "name", e.target.value)}
                              className={`h-8 bg-transparent ${isNameInvalid ? "border-destructive focus-visible:ring-destructive" : "border-transparent hover:border-input focus-visible:border-input"}`}
                              placeholder="Required"
                            />
                          </td>
                          <td className="px-4 py-3">
                            <Input 
                              value={row.sku || ""} 
                              onChange={(e) => handleRowChange(idx, "sku", e.target.value)}
                              className="h-8 bg-transparent border-transparent hover:border-input focus-visible:border-input"
                            />
                          </td>
                          <td className="px-4 py-3">
                            <Input 
                              type="number"
                              value={row.price === null || row.price === undefined ? "" : row.price} 
                              onChange={(e) => handleRowChange(idx, "price", parseFloat(e.target.value))}
                              className={`h-8 bg-transparent ${isPriceInvalid ? "border-destructive focus-visible:ring-destructive" : "border-transparent hover:border-input focus-visible:border-input"}`}
                              step="0.01"
                            />
                          </td>
                          <td className="px-4 py-3">
                            <Input 
                              type="number"
                              value={row.quantity === null || row.quantity === undefined ? "" : row.quantity} 
                              onChange={(e) => handleRowChange(idx, "quantity", parseInt(e.target.value, 10))}
                              className="h-8 bg-transparent border-transparent hover:border-input focus-visible:border-input"
                            />
                          </td>
                          <td className="px-4 py-3">
                            <Input 
                              value={row.category || ""} 
                              onChange={(e) => handleRowChange(idx, "category", e.target.value)}
                              className="h-8 bg-transparent border-transparent hover:border-input focus-visible:border-input"
                            />
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </div>

            <div className="flex justify-between items-center pt-4">
              <Button variant="outline" onClick={() => setStep(1)} disabled={confirmImport.isPending}>
                Back to Upload
              </Button>
              <Button 
                onClick={handleConfirm} 
                disabled={confirmImport.isPending || rows.some(r => !r.name || r.price === undefined || isNaN(Number(r.price)) || Number(r.price) < 0)}
              >
                {confirmImport.isPending ? "Saving to Catalog..." : "Confirm & Import Data"}
                {!confirmImport.isPending && <CheckCircle2 className="w-4 h-4 ml-2" />}
              </Button>
            </div>
          </div>
        )}

        {step === 3 && (
          <div className="animate-in fade-in zoom-in-95 duration-500 flex justify-center py-12">
            <Card className="w-full max-w-md border-primary/20 shadow-md">
              <CardContent className="p-12 flex flex-col items-center justify-center text-center space-y-6">
                <div className="w-24 h-24 bg-green-100 text-green-600 rounded-full flex items-center justify-center animate-in zoom-in duration-500 delay-150">
                  <CheckCircle2 className="w-12 h-12" />
                </div>
                <div className="space-y-2">
                  <h2 className="text-3xl font-bold tracking-tight">Import Complete</h2>
                  <p className="text-muted-foreground">The product catalog has been successfully updated with the new data.</p>
                </div>
                <div className="flex flex-col w-full gap-3 pt-6">
                  <Button size="lg" onClick={() => setLocation("/products")}>
                    View Products Catalog
                  </Button>
                  <Button size="lg" variant="outline" onClick={() => {
                    setStep(1);
                    setFile(null);
                    setRows([]);
                    setImportErrors([]);
                  }}>
                    Import Another File
                  </Button>
                </div>
              </CardContent>
            </Card>
          </div>
        )}
      </div>
    </Layout>
  );
}
