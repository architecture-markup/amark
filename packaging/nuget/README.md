# NuGet reservation package for amark

`Amark.csproj` builds a placeholder package that reserves the `amark` id on NuGet. It ships no
assemblies. `PACKAGE.md` is the README that nuget.org shows.

## Publishing

```bash
cd packaging/nuget
dotnet pack -c Release
dotnet nuget push bin/Release/amark.0.1.0.nupkg \
  --api-key <YOUR_NUGET_API_KEY> \
  --source https://api.nuget.org/v3/index.json
```

Get an API key at <https://www.nuget.org/account/apikeys>. Create the account and
enable 2FA first. The first successful push reserves the `amark` id for your
account. Bump `<Version>` in `Amark.csproj` for any later push.
