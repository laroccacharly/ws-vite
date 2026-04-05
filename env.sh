alias server="(cd server && uv run fastapi dev main.py)"
alias ui="(cd vite-ws && bun dev)"
alias docker-build="docker build -t ws-vite-server ./server"
alias docker-run="docker run --rm -it -p 8000:8080 -e PORT=8080 ws-vite-server"


alias cli="uv --project cli run ws-cli"
alias deploy="cli deploy"
alias status="cli status"
alias shut-down="cli shut-down"
alias list-images="cli list-images"
alias image-clean-up="cli image-clean-up"