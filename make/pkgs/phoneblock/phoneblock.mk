$(call PKG_INIT_BIN, 2.0.3-rc4)
$(PKG)_SOURCE_DOWNLOAD_NAME:=dongle-v$($(PKG)_VERSION).tar.gz
$(PKG)_SOURCE:=$(pkg)-$($(PKG)_VERSION).tar.gz
$(PKG)_HASH:=c3ab253636dc8d460bdbd742f1cda6f548979ab3a1b970d27bbeb84399583fe1
$(PKG)_SITE:=https://github.com/haumacher/phoneblock/archive/refs/tags
### WEBSITE:=https://phoneblock.net/
### MANPAGE:=https://github.com/haumacher/phoneblock/tree/master/phoneblock-dongle
### CHANGES:=https://github.com/haumacher/phoneblock/releases
### CVSREPO:=https://github.com/haumacher/phoneblock

$(PKG)_SRC_DIR:=$($(PKG)_DIR)/phoneblock-dongle/firmware
$(PKG)_BUILD_DIR:=$($(PKG)_SRC_DIR)/build/linux-host

$(PKG)_BINARY:=$($(PKG)_BUILD_DIR)/phoneblock-dongle
$(PKG)_TARGET_BINARY:=$($(PKG)_DEST_DIR)/usr/bin/phoneblock-dongle

$(PKG)_WEB_DIR:=$($(PKG)_BUILD_DIR)/web
$(PKG)_TARGET_WEB_DIR:=$($(PKG)_DEST_DIR)/usr/share/phoneblock/web

$(PKG)_DEPENDS_ON += curl openssl libcjson libsrtp2 libmicrohttpd

# PhoneBlock keeps blocklists, call list and recordings here (RAM).
$(PKG)_DATA_DIR:=/var/tmp/phoneblock

# The upstream Makefile calls "pkg-config" for its dependencies. This small
# wrapper, first in PATH for the build, points it to the target staging dir.
$(PKG)_PKGCONFIG_DIR:=$(abspath $($(PKG)_DIR))/.freetz-pkgconfig
$(PKG)_PKGCONFIG_LIBDIR:=$(TARGET_TOOLCHAIN_STAGING_DIR)/usr/lib/pkgconfig


$(PKG_SOURCE_DOWNLOAD)
$(PKG_UNPACKED)
$(PKG_CONFIGURED_NOP)

$($(PKG)_BINARY): $($(PKG)_DIR)/.configured
	mkdir -p $(PHONEBLOCK_PKGCONFIG_DIR)
	printf '#!/bin/sh\nPKG_CONFIG_LIBDIR=%s PKG_CONFIG_PATH=%s exec %s "$$@"\n' \
		"$(PHONEBLOCK_PKGCONFIG_LIBDIR)" "$(PHONEBLOCK_PKGCONFIG_LIBDIR)" \
		"$(FREETZ_BASE_DIR)/tools/path/pkgconf" > $(PHONEBLOCK_PKGCONFIG_DIR)/pkg-config
	chmod 755 $(PHONEBLOCK_PKGCONFIG_DIR)/pkg-config
	$(MAKE_ENV) PATH="$(PHONEBLOCK_PKGCONFIG_DIR):$(subst ",,$(TARGET_PATH))" \
		$(MAKE) -C $(PHONEBLOCK_SRC_DIR)/linux \
		CC="$(TARGET_CC)" \
		AR="$(TARGET_AR)" \
		CFLAGS="$(TARGET_CFLAGS)" \
		LDFLAGS="$(TARGET_LDFLAGS)" \
		PHONEBLOCK_VERSION="$(PHONEBLOCK_VERSION)" \
		PHONEBLOCK_DATA_DIR="$(PHONEBLOCK_DATA_DIR)" \
		phoneblock_linux

$($(PKG)_TARGET_BINARY): $($(PKG)_BINARY)
	$(INSTALL_BINARY_STRIP)
	mkdir -p $(PHONEBLOCK_TARGET_WEB_DIR)
	cp -a $(PHONEBLOCK_WEB_DIR)/. $(PHONEBLOCK_TARGET_WEB_DIR)/

$(pkg):

$(pkg)-precompiled: $($(PKG)_TARGET_BINARY)


$(pkg)-clean:
	-$(SUBMAKE) -C $(PHONEBLOCK_SRC_DIR)/linux clean
	$(RM) -r $(PHONEBLOCK_WEB_DIR)

$(pkg)-uninstall:
	$(RM) -r $(PHONEBLOCK_TARGET_BINARY) $(PHONEBLOCK_TARGET_WEB_DIR)

$(PKG_FINISH)
