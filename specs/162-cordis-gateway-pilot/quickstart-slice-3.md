# Spec 162 slice 3 crash trial

This is the SC-4 measurement. It runs on a replica of the Swarm definition inside a throwaway Docker-in-Docker container, so the host's own Docker never enters Swarm mode. It never touches netcup, the hub database, a real WhatsApp number or the Protopi dev gateway.

## Before you start

1. Check free disk with `df -h /`. Stop this part below 40 GB free. The gateway image is about 11 GB and is stored twice (host and inner Docker).
2. Build the gateway image from the exact PR head with the repository `Dockerfile`, and record its image ID. A warm local image is a spec precondition; cold pulls are out of scope.
3. Start `docker:dind` with `--privileged` (Docker-in-Docker needs it; name this in the report). Load the image into it with `docker save | docker exec -i <dind> docker load`. Run `docker swarm init` inside it and label the node `minion.storage=netcup-local`.

## Stack

Derive the gateway service from `gateway-default` in `deploy/swarm/stack.yml`. Keep `restart_policy`, `update_config`, `rollback_config`, `stop_grace_period`, healthcheck, host-mode port 18789, the entrypoint config and the state volume. Replace secrets with synthetic ones. Drop the Tailscale and exe.dev mounts, which are unrelated to restart. Record every other difference in the report.

Add:

- a fake IRC server service, which logs a timestamp when the gateway registers (the fake channel);
- a fixture plugin in the state volume that registers one method which throws on the next tick (the fatal-handler trigger);
- a seeded in-flight turn row from an earlier instance (for the no-replay check).

## Delivery-lease probe

Before the 20 trials, run `run-trial.mjs lease`: it writes a recovery lease owned by the running gateway's PID, kills the task with `SIGKILL`, and reads the replacement's log. On the unfixed image the replacement refused it ("Queue lease recovery is held by live pid 52"). On the fixed image the lease must be reclaimed.

## Trial

Run 20 trials, alternating a handler crash (the fixture method) and `docker kill --signal KILL` on the task's container. Wait at least the restart `window` (2 m) between trials so `max_attempts: 3` never applies. Per trial record:

| Stage | Start | End |
| --- | --- | --- |
| Exit → replacement | Old container `State.FinishedAt` | New task's container `State.StartedAt` |
| Replacement → authenticated RPC | New `State.StartedAt` | First successful authenticated RPC from the WS probe |
| RPC → both connections | First RPC | Later of probe connected and fake IRC registration |

Pass: every trial back within 30 s of observed exit. Handler trials leave one crash record that appears once in the event store after restart. `SIGKILL` trials leave a supervisor record: task ID, exit code 137 and state timestamp from `docker inspect`. No trial starts the seeded turn again.

## Cleanup

Stop and remove the dind container and its anonymous volumes. Confirm `docker info --format '{{.Swarm.LocalNodeState}}'` on the host still prints `inactive`.

If Docker-in-Docker cannot reproduce the restart policy faithfully, do not improvise on a real host. Report the options instead.
