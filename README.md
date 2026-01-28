# Homebox Complete Server Setup

A complete, integrated backup of the Homebox ecosystem with label printing, autoprint, and CUPS integration.

## 📦 Repository Structure

This monorepo contains all components needed to run a fully functional Homebox server with print automation:

```
├── homebox/                    # Core Homebox application (upstream)
├── homebox-companion/          # Companion API service with autoprint support
├── homebox-label-studio/       # Label design and printing interface
├── homebox-print-addon/        # DYMO printer integration service
├── CUPS_PRINTER_SETUP.md       # CUPS configuration guide
├── detach-dymo-usblp.sh        # DYMO USB device initialization
└── docker-compose.yml          # Main orchestration
```

## 🚀 Quick Start

### Prerequisites
- Docker & Docker Compose
- Linux host with CUPS (for printer support)
- Git

### Clone and Setup

```bash
git clone https://github.com/gorick1/homebox-server-complete.git
cd homebox-server-complete
docker-compose up -d
```

### Access Services

- **Homebox**: http://localhost:7745
- **Label Studio**: http://localhost:5173
- **CUPS Web Interface**: http://localhost:631
- **Companion API**: http://localhost:5000

## 📋 Component Descriptions

### Homebox
The main inventory management application with full CRUD operations for items, locations, and assets.
- **Source**: [hay-kot/homebox](https://github.com/hay-kot/homebox)
- **Port**: 7745
- **Tech**: Go backend, Vue/Nuxt frontend

### Homebox Companion
Extended API service providing:
- Autoprint workflow integration
- Enhanced server API endpoints
- Print job queue management
- **Port**: 5000
- **Tech**: Python FastAPI

### Homebox Label Studio
Professional label design and printing interface:
- Drag-and-drop template editor
- CUPS integration
- Print preview
- Auto-print on item assignment
- **Port**: 5173
- **Tech**: TypeScript/React (Vite)

### Homebox Print Addon
DYMO printer driver and USB device management:
- DYMO hardware detection
- Label printing service
- Print queue management
- **Tech**: Python

## 🖨️ Printer Setup

### CUPS Configuration
See [CUPS_PRINTER_SETUP.md](CUPS_PRINTER_SETUP.md) for detailed setup instructions including:
- Network printer configuration
- DYMO USB printer setup
- Print queue creation
- Permission configuration

### DYMO USB Printer
Run the setup script to initialize USB device:
```bash
./detach-dymo-usblp.sh
```

## 🔧 Configuration

### Environment Variables
Create `.env` file in the root directory:

```env
# Homebox
HOMEBOX_PORT=7745
HOMEBOX_DB_PATH=/data/homebox

# Companion API
COMPANION_PORT=5000
COMPANION_AUTOPRINT=true

# Label Studio
LABEL_STUDIO_PORT=5173

# CUPS
CUPS_HOST=cups
CUPS_PORT=631
```

### Docker Volumes
- `homebox-data`: Homebox database and uploads
- `companion-data`: Companion API state
- `label-studio-data`: Label templates and cache
- `cups-data`: CUPS configuration and queue
- `homebox-print-addon-data`: Print logs and cache

## 🐳 Docker Compose

The setup includes a multi-container deployment with:
- Homebox service
- Companion API service
- Label Studio frontend
- CUPS print server
- Print addon service
- Shared network for inter-service communication

### Build and Start
```bash
docker-compose build
docker-compose up -d
```

### View Logs
```bash
docker-compose logs -f [service-name]
```

### Stop Services
```bash
docker-compose down
```

## 📝 Workflows

### Auto-Print on Item Assignment
1. Item assigned in Homebox
2. Label Studio triggered via webhook
3. Template populated with item data
4. Label auto-printed to CUPS queue
5. Print status updated in Companion API

### Manual Label Printing
1. Open Label Studio (port 5173)
2. Select template
3. Configure item data
4. Preview label
5. Print to configured printer

## 🔗 Integration Points

### Homebox → Companion
- Webhooks on item assignment
- API calls for print queue status

### Companion → Label Studio
- Template retrieval
- Print job initialization

### Label Studio → CUPS
- Direct CUPS printing
- Print queue management

## 📚 Documentation

- **[CUPS Setup Guide](CUPS_PRINTER_SETUP.md)** - Full printer configuration
- **[DYMO USB Setup](detach-dymo-usblp.sh)** - USB device initialization script
- Individual component READMEs in respective directories

## 🐛 Troubleshooting

### Print Jobs Not Processing
1. Check CUPS service: `docker-compose logs cups`
2. Verify printer configuration: http://localhost:631
3. Check Companion API logs: `docker-compose logs companion`

### Label Studio Connection Issues
1. Verify network: `docker network inspect homebox-complete_homebox-net`
2. Check API endpoint configuration
3. Review browser console for CORS issues

### DYMO Printer Not Detected
1. Run: `./detach-dymo-usblp.sh`
2. Check device: `lsusb | grep DYMO`
3. Review print addon logs: `docker-compose logs print-addon`

## 🔄 Updates and Maintenance

### Pull Latest Updates
```bash
git pull
docker-compose build --no-cache
```

### Database Backup
```bash
docker-compose exec homebox tar czf /data/homebox/backup.tar.gz /data/homebox
docker cp homebox_homebox_1:/data/homebox/backup.tar.gz ./
```

### Full System Backup
```bash
docker-compose down
tar czf homebox-complete-backup.tar.gz \
  homebox-data/ \
  companion-data/ \
  label-studio-data/ \
  cups-data/
```

## 🤝 Contributing

This is a backup/integration repository combining:
- Upstream Homebox project
- Custom companion extensions
- Label Studio integration
- Print automation

For upstream improvements, contribute to the respective projects.

## 📄 License

Respects the licenses of all included components:
- Homebox: Apache 2.0
- Homebox Companion: GPL 3.0
- Label Studio: Apache 2.0
- Print Addon: MIT

## 🆘 Support

For issues specific to:
- **Homebox core**: See [hay-kot/homebox](https://github.com/hay-kot/homebox)
- **Companion API**: Review local modifications in `homebox-companion/`
- **Label Integration**: Check `homebox-label-studio/` documentation
- **Print Setup**: See [CUPS_PRINTER_SETUP.md](CUPS_PRINTER_SETUP.md)

## 📅 Last Updated
January 27, 2026

---

**This is a complete working backup of your server setup as of this date.**
