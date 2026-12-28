
(.venv) PS C:\Users\PC\PycharmProjects\bizpulse> cd C:\Users\PC\PycharmProjects\bizpulse
(.venv) PS C:\Users\PC\PycharmProjects\bizpulse> Test-Path README.md
True
(.venv) PS C:\Users\PC\PycharmProjects\bizpulse> if ($env:DATABASE_URL) { "set - STOP, close this tab" } else { "not set" }
not set
(.venv) PS C:\Users\PC\PycharmProjects\bizpulse> cd C:\Users\PC\PycharmProjects\bizpulse
(.venv) PS C:\Users\PC\PycharmProjects\bizpulse> (Get-Content README.md).Count
0
(.venv) PS C:\Users\PC\PycharmProjects\bizpulse> Get-Content README.md -TotalCount 25
(.venv) PS C:\Users\PC\PycharmProjects\bizpulse> if ($env:DATABASE_URL) { "set - STOP, close this tab" } else { "not set" }
not set
(.venv) PS C:\Users\PC\PycharmProjects\bizpulse> cd C:\Users\PC\PycharmProjects\bizpulse
(.venv) PS C:\Users\PC\PycharmProjects\bizpulse> (Get-Content README.md).Count
0
(.venv) PS C:\Users\PC\PycharmProjects\bizpulse> Get-Content README.md -Tail 3
