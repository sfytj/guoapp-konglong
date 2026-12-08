package core

import (
	"os"
	"strings"
)

// 站源热更新通道。公钥固定写在二进制里，更新包必须由配套私钥签名，
// 服务器只负责分发，拿到内容也无法伪造。
//
// 发布方式见 scripts/publish_source.py：把 dist/v1/modules/hongguo/ 下的
// latest.json 与 zip 上传到 GitHub 仓库即可，App 启动时会自动检查。
const (
	sourceUpdatePublicKey = "dIhPBvgY/DiquuOM6i98368C9OHb8/7R/hncXNw+OWU="

	// 国内优先走镜像，最后才回落到 GitHub 官方地址与 jsDelivr。
	// 任意一个镜像拿到的内容都会做签名与 SHA-256 校验。
	sourceUpdateServers = "https://gh-proxy.com/https://raw.githubusercontent.com/sfytj/hongguo/main," +
		"https://ghfast.top/https://raw.githubusercontent.com/sfytj/hongguo/main," +
		"https://raw.githubusercontent.com/sfytj/hongguo/main," +
		"https://cdn.jsdelivr.net/gh/sfytj/hongguo@main"
)

func init() {
	if override := strings.TrimSpace(os.Getenv("GUOAPP_SOURCE_UPDATE_SERVERS")); override != "" {
		nativeModuleUpdateServer = override
	} else {
		nativeModuleUpdateServer = sourceUpdateServers
	}
	nativeModuleUpdatePublicKey = sourceUpdatePublicKey
}
