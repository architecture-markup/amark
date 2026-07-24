# Architecture Markup (amark)

This NuGet package **reserves the `amark` id** for Architecture Markup (AMARK). The
reference tooling is the `amark` CLI. No release has been published yet.

- Project & docs: <https://github.com/architecture-markup/amark>
- License: MIT

---

## Publishing this reservation package

The package ships no assemblies. It exists to hold the name. To publish it:

```bash
cd packaging/nuget
dotnet pack -c Release
dotnet nuget push bin/Release/amark.0.1.0.nupkg \
  --api-key <YOUR_NUGET_API_KEY> \
  --source https://api.nuget.org/v3/index.json
```

Get an API key at <https://www.nuget.org/account/apikeys> (create the account and
enable 2FA first). The first successful push reserves the `amark` id for your
account. Bump `<Version>` in `Amark.csproj` for any later push.
