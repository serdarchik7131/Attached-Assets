import { Link, useLocation } from "wouter";
import { LayoutDashboard, Package, Upload, HardDriveDownload } from "lucide-react";
import { cn } from "@/lib/utils";

export function Layout({ children }: { children: React.ReactNode }) {
  const [location] = useLocation();

  const navigation = [
    { name: "Dashboard", href: "/", icon: LayoutDashboard },
    { name: "Products", href: "/products", icon: Package },
    { name: "Import", href: "/import", icon: Upload },
  ];

  return (
    <div className="flex min-h-screen w-full bg-muted/20">
      {/* Sidebar */}
      <aside className="w-64 flex-col hidden border-r bg-card md:flex">
        <div className="p-6 flex items-center gap-2">
          <div className="bg-primary/10 text-primary p-2 rounded-lg">
            <HardDriveDownload className="w-5 h-5" />
          </div>
          <span className="font-semibold text-lg">Mahsulot Import</span>
        </div>
        <div className="flex-1 px-4 pb-4">
          <nav className="flex flex-col gap-1">
            {navigation.map((item) => {
              const isActive = location === item.href;
              return (
                <Link
                  key={item.name}
                  href={item.href}
                  className={cn(
                    "flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition-colors hover:bg-accent hover:text-accent-foreground",
                    isActive ? "bg-accent text-accent-foreground" : "text-muted-foreground"
                  )}
                >
                  <item.icon className="h-4 w-4" />
                  {item.name}
                </Link>
              );
            })}
          </nav>
        </div>
      </aside>

      {/* Main Content */}
      <main className="flex-1 flex flex-col">
        <header className="h-14 border-b flex items-center px-6 bg-card md:hidden">
          <span className="font-semibold text-lg flex items-center gap-2">
            <HardDriveDownload className="w-5 h-5 text-primary" />
            Mahsulot Import
          </span>
        </header>
        <div className="flex-1 p-6 lg:p-8 max-w-7xl mx-auto w-full">
          {children}
        </div>
      </main>
    </div>
  );
}
