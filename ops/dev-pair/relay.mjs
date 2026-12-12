#!/usr/bin/env node
// Bound fixture network namespaces to explicit loopback and Unix-socket peers.
import net from 'node:net';

process.umask(0o077);

function endpoint(value) {
	if (value.startsWith('unix:/')) return { path: value.slice(5) };
	const match = /^tcp:([1-9][0-9]{0,4})$/.exec(value);
	if (!match || Number(match[1]) > 65535) throw new Error('expected unix:/path or tcp:port');
	return { host: '127.0.0.1', port: Number(match[1]) };
}

const args = process.argv.slice(2);
if (!args.length || args.length % 2) throw new Error('supply pairs of listen and target endpoints');
for (let index = 0; index < args.length; index += 2) {
	const listen = endpoint(args[index]);
	const target = endpoint(args[index + 1]);
	const server = net.createServer((incoming) => {
		const outgoing = net.createConnection(target);
		incoming.on('error', () => outgoing.destroy());
		outgoing.on('error', () => incoming.destroy());
		incoming.on('close', () => outgoing.destroy());
		outgoing.on('close', () => incoming.destroy());
		incoming.pipe(outgoing);
		outgoing.pipe(incoming);
	});
	server.listen(listen, () => console.log(`fixture relay ready ${args[index]}`));
}
