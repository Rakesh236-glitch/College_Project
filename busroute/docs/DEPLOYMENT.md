# Public deployment on Render

The project is configured for a single public Render web service. Route
searches are public; adding, editing, and deleting cities or routes requires a
server-side admin token. A persistent disk stores the network file across
deploys and restarts.

## Before deploying

- Push this project to a Git provider that Render can access.
- Have a Render account with billing enabled.
- Review the cost shown by Render before creating resources. The Blueprint
  uses the paid `0.5c-512mb` web-service plan and a 1 GB persistent disk; the
  disk is an additional paid resource. Prices and plan availability can
  change.

The deployment is not created until you connect the repository and apply the
Blueprint in your Render account.

## Deploy the Blueprint

1. In the Render Dashboard, choose **New → Blueprint** and connect the
   repository containing this project.
2. Select the repository and set **Blueprint Path** to `render.yaml` if this
   project is the repository root. In the `College_Project` repository, set
   it to `busroute/render.monorepo.yaml` instead.
3. Review the resources: one Docker web service and one persistent disk.
   Confirm the current price before applying.
4. Apply the Blueprint. Render builds the image from `Dockerfile`, supplies
   its `PORT` and external hostname, and checks `/healthz`.
5. Open the service's **Environment** settings and retrieve the generated
   `ADMIN_TOKEN`. Keep it private; do not commit it or put it in source code.
6. Open the service URL shown by Render. Enter the token in the
   **Administrator token** panel to unlock network editing in that browser
   tab. Use **Lock editing** when finished.

The Blueprint generates a strong secret automatically. The server accepts
network changes only when that secret is sent in an Authorization header over
the app's HTTPS origin. Route searches and the network listing remain public.
This is a shared administrator credential, not individual user accounts.

## Persistent network data

The disk is mounted at `/var/data`, and the service stores its network at
`/var/data/routes.txt`. If that file does not exist when the service first
starts, the current project file at `data/routes.txt` is copied there as the
initial network. Existing disk data is never replaced during startup, so city
and route edits survive normal redeploys and restarts.

The bundled `data/routes.txt` contains the project's current user-managed
network. Review it before deployment. Back it up before disk removal or other
storage changes. This file-backed setup is intended to run as one service
instance; do not increase the instance count or attach the disk to another
service.

## Custom domain

Render's generated service hostname is allowed automatically. If you add a
custom domain, set `BUSROUTE_ALLOWED_HOSTS` in the service environment to the
domain's hostname (without a scheme), for example `routes.example.com`.
Separate multiple hostnames with commas, then redeploy.

## Local development and troubleshooting

Render uses `BUSROUTE_PUBLIC=true`, `BUSROUTE_HOST=0.0.0.0`,
`BUSROUTE_DATA_FILE=/var/data/routes.txt`, and its assigned `PORT`. Do not
enable public binding locally without also enabling public mode and setting a
strong `ADMIN_TOKEN`.

If deployment fails, inspect the service logs for C++ compiler, network-file,
or startup errors. Confirm that the health check at `/healthz` returns
success, that the disk is mounted at `/var/data`, and that the generated
admin token is at least 32 characters. Never share the token in an issue,
commit, screenshot, or support request.
